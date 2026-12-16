-- Rooftop solar analysis queries (SQLite)
-- Every query starts with a header line of the form  -- [name] description
-- The notebook loads them by name. The view daily_yield (created in build_database.py) holds
-- the energy in kWh produced per kWp of panels on every day, for every city.

-- [data_overview] Size and coverage of the weather data
select count(*)                              as rows,
       count(distinct city)                  as cities,
       min(date)                             as first_day,
       max(date)                             as last_day,
       sum(radiation_mj_m2 is null)          as missing_radiation,
       sum(temp_max_c is null)               as missing_temperature,
       round(min(radiation_mj_m2), 1)        as min_radiation,
       round(max(radiation_mj_m2), 1)        as max_radiation
from daily_weather;

-- [days_per_city] Days reported per city (3,653 expected for 2015 to 2024)
select city, count(*) as days, count(distinct date) as distinct_days
from daily_weather
group by city
order by city;

-- [monthly_sunshine] Average daily sunshine (kWh per m2) by city and month
select city,
       month,
       round(avg(sunshine_kwh_m2), 2) as avg_sunshine_kwh_m2
from daily_yield
group by city, month
order by city, month;

-- [annual_yield] Energy per kWp of panels for each city and year, with the rank of each year
select city,
       year,
       round(sum(yield_kwh_kwp), 0)                                              as kwh_per_kwp,
       rank() over (partition by city order by sum(yield_kwh_kwp) desc)           as rank_best_first
from daily_yield
group by city, year
order by city, year;

-- [seasonal_share] Share of the year's energy produced in each season, averaged over the years
with seasons as (
    select city,
           year,
           case
               when month in ('12', '01', '02') then '1 Winter (Dec-Feb)'
               when month in ('03', '04', '05') then '2 Pre-monsoon (Mar-May)'
               when month in ('06', '07', '08', '09') then '3 Monsoon (Jun-Sep)'
               else '4 Post-monsoon (Oct-Nov)'
           end                          as season,
           sum(yield_kwh_kwp)           as kwh
    from daily_yield
    group by city, year, season
)
select city,
       season,
       round(100.0 * avg(kwh / (select sum(s2.kwh) from seasons s2 where s2.city = seasons.city and s2.year = seasons.year)), 1) as share_pct
from seasons
group by city, season
order by city, season;

-- [low_output_days] Share of days that produce less than half of a normal day
with city_avg as (
    -- the average daily output per city, used as the benchmark
    select city, avg(yield_kwh_kwp) as avg_daily
    from daily_yield
    group by city
)
select d.city,
       round(c.avg_daily, 2)                                           as avg_daily_kwh_kwp,
       round(100.0 * avg(d.yield_kwh_kwp < 0.5 * c.avg_daily), 1)      as low_output_days_pct,
       round(100.0 * avg(case when d.month in ('06','07','08','09') then d.yield_kwh_kwp < 0.5 * c.avg_daily end), 1) as low_output_days_pct_in_monsoon
from daily_yield d
join city_avg c on c.city = d.city
group by d.city, c.avg_daily
order by low_output_days_pct desc;
