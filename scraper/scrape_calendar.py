# -*- coding: utf-8 -*-
"""
다우오피스 캘린더 API → 전사일정 수집
GET /api/calendar/event?timeMin=...&timeMax=...&calendarIds[]=10
"""
import os, sys
from datetime import date, timedelta
from dotenv import load_dotenv
import requests
import httpx
from supabase import create_client
from supabase.client import ClientOptions

sys.stdout.reconfigure(encoding='utf-8')
load_dotenv()

BASE         = 'https://po.dongkoo.co.kr'
DAOU_ID      = os.getenv('DAOU_ID')
DAOU_PW      = os.getenv('DAOU_PW')
OWNER        = 'system_calendar'
CALENDAR_ID  = 10   # 전사일정 (11은 휴일일정 → 제외)
DAYS_AHEAD   = 45

supabase = create_client(
    os.getenv('SUPABASE_URL'),
    os.getenv('SUPABASE_KEY'),
    options=ClientOptions(
        headers={"x-app-token": "dkbio-cal-2026"},
        httpx_client=httpx.Client(http2=False),
    ),
)
supabase_admin = create_client(
    os.getenv('SUPABASE_URL'),
    os.getenv('SUPABASE_SERVICE_KEY'),
    options=ClientOptions(httpx_client=httpx.Client(http2=False)),
)


FIXED_USER_ID = '20230005'  # 김수민


def get_credential():
    pw_res = supabase_admin.rpc('get_daou_password', {'p_user_id': FIXED_USER_ID}).execute()
    pw = pw_res.data
    if not pw or pw == '1234':
        raise RuntimeError(f'{FIXED_USER_ID} 비밀번호를 찾을 수 없습니다.')
    return FIXED_USER_ID, pw


def disable_scraping(user_id, reason):
    """로그인 실패 시 비밀번호를 초기값('1234')으로 되돌려 재시도를 막는다.

    몇 번 틀리면 계정이 잠기는지 알 수 없으므로 한 번만 실패해도 멈춘다.
    '1234' 가 되면 check_login RPC 가 needs_setup=true 를 돌려주어
    본인이 앱을 열었을 때 비밀번호 설정 화면이 뜨고, 다우오피스로 검증된
    새 비밀번호가 저장되면 다시 돌아간다.
    """
    try:
        supabase_admin.table('users').update({'password': '1234'}).eq('user_id', user_id).execute()
        print(f'[{user_id}] 스크래핑 중단 — {reason}. '
              f'본인이 앱에서 비밀번호를 다시 입력하면 재개됩니다.')
    except Exception as e:
        print(f'[{user_id}] 중단 처리 실패: {e}')


def login():
    uid, pw = get_credential()
    s = requests.Session()
    s.headers['User-Agent'] = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'
    r = s.post(f'{BASE}/api/login', json={'username': uid, 'password': pw})
    if r.status_code != 200:
        # 계정 잠김을 막으려면 재시도하면 안 된다. 한 번 실패하면 바로 멈춘다.
        disable_scraping(uid, f'로그인 실패 ({r.status_code})')
        raise RuntimeError(f'로그인 실패 ({r.status_code})')
    return s


def fetch_events(session):
    today    = date.today()
    time_min = f"{today.isoformat()}T00:00:00.000+09:00"
    time_max = f"{(today + timedelta(days=DAYS_AHEAD)).isoformat()}T23:59:59.999+09:00"

    r = session.get(
        f'{BASE}/api/calendar/event',
        params=[
            ('timeMin', time_min),
            ('timeMax', time_max),
            ('includingAttendees', 'true'),
            ('calendarIds[]', CALENDAR_ID),
        ],
        headers={'Accept': 'application/json, text/javascript, */*; q=0.01',
                 'X-Requested-With': 'XMLHttpRequest'},
    )
    data = r.json()
    if data.get('code') != '200':
        raise RuntimeError(f'API 오류: {data}')
    return [e for e in data.get('data', []) if e.get('calendarId') == CALENDAR_ID]



def scrape():
    print('[1] 다우오피스 로그인...')
    session = login()
    print('    완료')

    print(f'[2] 캘린더 API 호출 (전사일정, 오늘~{DAYS_AHEAD}일)...')
    events = fetch_events(session)
    print(f'    {len(events)}건 조회')

    # 오늘 이후 기존 데이터만 삭제 → 과거 데이터는 보존
    today = date.today().isoformat()
    print('[3] 오늘 이후 기존 데이터 삭제...')
    supabase.table('manual_events').delete() \
        .eq('owner', OWNER).gte('start_date', today).execute()

    if not events:
        print('저장할 일정 없음')
        return

    records = [{
        'title':        ev['summary'],
        'event_type':   'company',
        'owner':        OWNER,
        'is_team':      True,
        'start_date':   ev['startTime'][:10],
        'end_date':     ev['endTime'][:10],
        'start_time':   ev['startTime'][11:16] if ev.get('timeType') == 'timed' else None,
        'end_time':     ev['endTime'][11:16]   if ev.get('timeType') == 'timed' else None,
        'meeting_room': ev.get('location') or None,
    } for ev in events]

    supabase.table('manual_events').insert(records).execute()
    print(f'완료: {len(records)}건 저장')


if __name__ == '__main__':
    scrape()
