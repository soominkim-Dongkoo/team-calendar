-- 거래처(도매상)별 일자 매출
-- SalesUpload.exe 가 sales_data / sales_detail 과 같은 방식으로 올린다.
--   날짜 x 거래처로 집계, 판매는 amount / 반품은 returns (둘 다 양수)
-- 업로드 시 해당 기간을 지우고 다시 넣으므로 중복은 생기지 않는다.
--
-- 반드시 업로더 수정본 배포 "전에" 실행할 것
-- (테이블 없이 새 업로더가 돌면 업로드가 실패한다)

create table if not exists sales_customer (
  sale_date     date not null,
  customer_code text not null,
  customer_name text,
  amount        bigint not null default 0,
  returns       bigint not null default 0,
  primary key (sale_date, customer_code)
);

create index if not exists sales_customer_date_idx on sales_customer (sale_date);

-- sales_data / sales_detail 과 같은 접근 정책 (x-app-token 헤더가 있어야 조회)
alter table sales_customer enable row level security;

drop policy if exists sales_customer_read on sales_customer;
create policy sales_customer_read on sales_customer
  for select to anon, authenticated
  using (current_setting('request.headers', true)::json ->> 'x-app-token' = 'dkbio-cal-2026');

-- 업로더가 기간을 지우고 다시 넣으므로 insert/delete 권한도 필요하다.
-- (읽기 정책만 있으면 업로드가 401 로 실패한다)
drop policy if exists sales_customer_insert on sales_customer;
create policy sales_customer_insert on sales_customer
  for insert to anon, authenticated
  with check (current_setting('request.headers', true)::json ->> 'x-app-token' = 'dkbio-cal-2026');

drop policy if exists sales_customer_delete on sales_customer;
create policy sales_customer_delete on sales_customer
  for delete to anon, authenticated
  using (current_setting('request.headers', true)::json ->> 'x-app-token' = 'dkbio-cal-2026');
