# Verification checklist

Generated 2026-12-30 19:12Z from `data/*.yaml`. Every item below is `verified: false`.

**110 items to verify.**

How to verify: open the source link, check the item, then set `verified: true` on that record in the YAML and run `python -m michours.loader data`. The loader writes a new version; the old one is kept. A day is only answered (not `unknown`) when the exchange, coverage, schedule and any special-day records it uses are all verified.

Times are exchange-local unless marked Z.

## XETR: Deutsche Börse Xetra

Source: <https://www.cashmarket.deutsche-boerse.com/cash-en/trading/trading-calendar-and-trading-hours>

- [ ] Exchange: Deutsche Börse Xetra, time zone `Europe/Berlin`, country DE
- [ ] Thu 06 May 2027: modified hours, Ascension Day (late retail trading ends 20:00) (Extended Xetra Retail Service (early) 08:00–08:55; Opening auction 08:55–09:00; Continuous trading 09:00–13:00; Intraday auction 13:00–13:02; Continuous trading 13:02–17:30; Closing auction 17:30–17:35; Trade-at-Close 17:35–17:40; Extended Xetra Retail Service (late) 17:30–20:00)
- [ ] Mon 17 May 2027: modified hours, Whit Monday (late retail trading ends 20:00) (Extended Xetra Retail Service (early) 08:00–08:55; Opening auction 08:55–09:00; Continuous trading 09:00–13:00; Intraday auction 13:00–13:02; Continuous trading 13:02–17:30; Closing auction 17:30–17:35; Trade-at-Close 17:35–17:40; Extended Xetra Retail Service (late) 17:30–20:00)
- [ ] Thu 27 May 2027: modified hours, Corpus Christi (late retail trading ends 20:00) (Extended Xetra Retail Service (early) 08:00–08:55; Opening auction 08:55–09:00; Continuous trading 09:00–13:00; Intraday auction 13:00–13:02; Continuous trading 13:02–17:30; Closing auction 17:30–17:35; Trade-at-Close 17:35–17:40; Extended Xetra Retail Service (late) 17:30–20:00)

Source: <https://www.cashmarket.deutsche-boerse.com/resource/blob/4481276/1b643791fcb4d60bdd7f25efad3f4626/data/deutsche-boerse-trading-calendar-2026.pdf>

- [ ] Coverage 2026-01-01 to 2026-12-29: the holiday and early-close list for this range is complete
- [ ] Coverage 2026-12-31 to 2026-12-31: the holiday and early-close list for this range is complete
- [ ] Thu 01 Jan 2026: holiday, New Year's Day
- [ ] Fri 03 Apr 2026: holiday, Good Friday
- [ ] Mon 06 Apr 2026: holiday, Easter Monday
- [ ] Fri 01 May 2026: holiday, Labour Day
- [ ] Thu 24 Dec 2026: holiday, Christmas Eve
- [ ] Fri 25 Dec 2026: holiday, Christmas Day
- [ ] Thu 31 Dec 2026: holiday, New Year's Eve

Source: <https://www.cashmarket.deutsche-boerse.com/resource/blob/5674438/db983db1c0f7a3819ff84f8460793062/data/deutsche-boerse-trading-calendar-2027.pdf>

- [ ] Coverage 2027-01-01 to 2027-12-29: the holiday and early-close list for this range is complete
- [ ] Coverage 2027-12-31 to 2027-12-31: the holiday and early-close list for this range is complete
- [ ] Fri 01 Jan 2027: holiday, New Year's Day
- [ ] Fri 26 Mar 2027: holiday, Good Friday
- [ ] Mon 29 Mar 2027: holiday, Easter Monday
- [ ] Fri 24 Dec 2027: holiday, Christmas Eve
- [ ] Fri 31 Dec 2027: holiday, New Year's Eve

Source: <https://www.cashmarket.deutsche-boerse.com/resource/blob/4758656/53415ecf604c18ecf5486d49efcde431/data/Auction%20schedule-deutscheboerse-xetra.pdf>

- [ ] Regular schedule from 2026-01-01 (open-ended), ISO weekdays 1,2,3,4,5: Extended Xetra Retail Service (early) 08:00–08:55; Opening auction 08:55–09:00; Continuous trading 09:00–13:00; Intraday auction 13:00–13:02; Continuous trading 13:02–17:30; Closing auction 17:30–17:35; Trade-at-Close 17:35–17:40; Extended Xetra Retail Service (late) 17:30–22:00

**Missing or not confirmed**

- **30 Dec 2026 (final trading session).** The circular gives phase start times (pre-trading 7:00, retail early 8:00, opening auction call 8:55, intraday auction call 13:00, closing auction call 14:00, end of post-trading 15:00) but not when continuous trading resumes after the auctions. Left out of coverage. Source: https://www.cashmarket.deutsche-boerse.com/resource/blob/5673886/22764993c4b1617c5f465186066344e6/data/Final%20trading%20session%202026.pdf
- **30 Dec 2027.** Deutsche Börse says different hours may apply and a circular will follow. Left out of coverage.
- **Regular-day pre-trading start.** Not stated on the pages read, so no pre_open session is recorded.
- Assumption to confirm: on 6, 17 and 27 May 2027 only late retail trading changes (ends 20:00).
- Assumption to confirm: session times are for DAX/TecDAX/MDAX/SDAX instruments; other segments have different auction times (see the auction schedule PDF).

## XLON: London Stock Exchange

Source: <https://www.londonstockexchange.com/equities-trading/business-days>

- [ ] Exchange: London Stock Exchange, time zone `Europe/London`, country GB
- [ ] Coverage 2026-12-24 to 2027-12-31: the holiday and early-close list for this range is complete
- [ ] Thu 24 Dec 2026: early close, Christmas Holiday half day (Pre-trading 05:05–07:50; Opening auction call 07:50–08:00; Regular trading 08:00–12:30; Closing auction call 12:30–12:35; Closing price crossing session 12:35–12:40; Post close 12:40–13:15)
- [ ] Fri 25 Dec 2026: holiday, Christmas Day
- [ ] Mon 28 Dec 2026: holiday, Boxing Day (substitute)
- [ ] Thu 31 Dec 2026: early close, New Year's Holiday half day (Pre-trading 05:05–07:50; Opening auction call 07:50–08:00; Regular trading 08:00–12:30; Closing auction call 12:30–12:35; Closing price crossing session 12:35–12:40; Post close 12:40–13:15)
- [ ] Fri 01 Jan 2027: holiday, New Year's Day
- [ ] Fri 26 Mar 2027: holiday, Good Friday
- [ ] Mon 29 Mar 2027: holiday, Easter Monday
- [ ] Mon 03 May 2027: holiday, Early May Bank Holiday
- [ ] Mon 31 May 2027: holiday, Spring Bank Holiday
- [ ] Mon 30 Aug 2027: holiday, Summer Bank Holiday
- [ ] Fri 24 Dec 2027: early close, Christmas Holiday half day (Pre-trading 05:05–07:50; Opening auction call 07:50–08:00; Regular trading 08:00–12:30; Closing auction call 12:30–12:35; Closing price crossing session 12:35–12:40; Post close 12:40–13:15)
- [ ] Mon 27 Dec 2027: holiday, Christmas Day (substitute)
- [ ] Tue 28 Dec 2027: holiday, Boxing Day (substitute)
- [ ] Fri 31 Dec 2027: early close, New Year's Holiday half day (Pre-trading 05:05–07:50; Opening auction call 07:50–08:00; Regular trading 08:00–12:30; Closing auction call 12:30–12:35; Closing price crossing session 12:35–12:40; Post close 12:40–13:15)

Source: <https://www.londonstockexchange.com/content/dam/lse/en_us/documents/technical-library/millennium-exchange-and-tradecho-business-parameters.xlsx>

- [ ] Regular schedule from 2026-12-24 (open-ended), ISO weekdays 1,2,3,4,5: Pre-trading 05:05–07:50; Opening auction call 07:50–08:00; Regular trading 08:00–16:30; Closing auction call 16:30–16:35; Closing price crossing session 16:35–16:40; Post close 16:40–17:15

**Missing or not confirmed**

- **2026 holidays before 24 Dec 2026.** The LSE table now starts at 24 Dec 2026, so 1 Jan to 23 Dec 2026 is outside coverage.

## XNAS: Nasdaq Stock Market

Source: <https://www.nasdaq.com/market-activity/stock-market-holiday-schedule>

- [ ] Exchange: Nasdaq Stock Market, time zone `America/New_York`, country US

**Missing or not confirmed**

- **All Nasdaq data.** https://www.nasdaqtrader.com/Trader.aspx?id=calendar returns a bot-check page (direct download) or an empty page (web fetch); nasdaq.com refuses the connection. Needed: 2026 market holidays and early closes, and pre-market / regular / after-hours session times. 2027 stays out unless a full official Nasdaq list is found. Save copies as described in sources/README.md.

## XNYS: New York Stock Exchange

Source: <https://www.nyse.com/markets/hours-calendars>

- [ ] Exchange: New York Stock Exchange, time zone `America/New_York`, country US
- [ ] Coverage 2027-01-01 to 2027-12-31: the holiday and early-close list for this range is complete
- [ ] Regular schedule from 2026-01-01 (open-ended), ISO weekdays 1,2,3,4,5: Pre-Opening Session 06:30–09:30; Early Trading Session 07:00–09:30; Core Trading Session 09:30–16:00
- [ ] Fri 01 Jan 2027: holiday, New Year's Day
- [ ] Mon 18 Jan 2027: holiday, Martin Luther King, Jr. Day
- [ ] Mon 15 Feb 2027: holiday, Washington's Birthday
- [ ] Fri 26 Mar 2027: holiday, Good Friday
- [ ] Mon 31 May 2027: holiday, Memorial Day
- [ ] Fri 18 Jun 2027: holiday, Juneteenth National Independence Day (observed)
- [ ] Mon 05 Jul 2027: holiday, Independence Day (observed)
- [ ] Mon 06 Sep 2027: holiday, Labor Day
- [ ] Thu 25 Nov 2027: holiday, Thanksgiving Day
- [ ] Fri 26 Nov 2027: early close, Day after Thanksgiving (early close) (Pre-Opening Session 06:30–09:30; Early Trading Session 07:00–09:30; Core Trading Session 09:30–13:00)
- [ ] Fri 24 Dec 2027: holiday, Christmas Day (observed)

Source: <https://ir.theice.com/press/news-details/2025/NYSE-Group-Announces-2026-2027-and-2028-Holiday-and-Early-Closings-Calendar/default.aspx>

- [ ] Coverage 2026-01-01 to 2026-12-31: the holiday and early-close list for this range is complete
- [ ] Thu 01 Jan 2026: holiday, New Year's Day
- [ ] Mon 19 Jan 2026: holiday, Martin Luther King, Jr. Day
- [ ] Mon 16 Feb 2026: holiday, Washington's Birthday
- [ ] Fri 03 Apr 2026: holiday, Good Friday
- [ ] Mon 25 May 2026: holiday, Memorial Day
- [ ] Fri 19 Jun 2026: holiday, Juneteenth National Independence Day
- [ ] Fri 03 Jul 2026: holiday, Independence Day (observed)
- [ ] Mon 07 Sep 2026: holiday, Labor Day
- [ ] Thu 26 Nov 2026: holiday, Thanksgiving Day
- [ ] Fri 27 Nov 2026: early close, Day after Thanksgiving (early close) (Pre-Opening Session 06:30–09:30; Early Trading Session 07:00–09:30; Core Trading Session 09:30–13:00)
- [ ] Thu 24 Dec 2026: early close, Christmas Eve (early close) (Pre-Opening Session 06:30–09:30; Early Trading Session 07:00–09:30; Core Trading Session 09:30–13:00)
- [ ] Fri 25 Dec 2026: holiday, Christmas Day

**Missing or not confirmed**

- 2026 dates were read from the ICE press release with a web fetch tool (a direct download returned HTTP 403). Check the 2026 items against the release itself.
- Assumption to confirm: the 2026 press release lists every 2026 holiday and early close (it presents the calendar but does not say "complete").
- Assumption to confirm: on early-close days (27 Nov 2026, 24 Dec 2026, 26 Nov 2027) only the core session changes; the sources state only the 1:00 p.m. close.

## XTKS: Tokyo Stock Exchange

Source: <https://www.jpx.co.jp/english/corporate/about-jpx/calendar/index.html>

- [ ] Exchange: Tokyo Stock Exchange, time zone `Asia/Tokyo`, country JP
- [ ] Coverage 2026-01-01 to 2027-12-31: the holiday and early-close list for this range is complete
- [ ] Thu 01 Jan 2026: holiday, New Year's Day
- [ ] Fri 02 Jan 2026: holiday, Market Holiday
- [ ] Sat 03 Jan 2026: holiday, Market Holiday
- [ ] Mon 12 Jan 2026: holiday, Coming of Age Day
- [ ] Wed 11 Feb 2026: holiday, National Foundation Day
- [ ] Mon 23 Feb 2026: holiday, Emperor's Birthday
- [ ] Fri 20 Mar 2026: holiday, Vernal Equinox
- [ ] Wed 29 Apr 2026: holiday, Showa Day
- [ ] Sun 03 May 2026: holiday, Constitution Memorial Day
- [ ] Mon 04 May 2026: holiday, Greenery Day
- [ ] Tue 05 May 2026: holiday, Children's Day
- [ ] Wed 06 May 2026: holiday, Constitution Memorial Day (May 3) observed
- [ ] Mon 20 Jul 2026: holiday, Marine Day
- [ ] Tue 11 Aug 2026: holiday, Mountain Day
- [ ] Mon 21 Sep 2026: holiday, Respect for the Aged Day
- [ ] Tue 22 Sep 2026: holiday, Holiday (Act on National Holidays, Rule 3, Paragraph 3)
- [ ] Wed 23 Sep 2026: holiday, Autumnal Equinox
- [ ] Mon 12 Oct 2026: holiday, Sports Day
- [ ] Tue 03 Nov 2026: holiday, Culture Day
- [ ] Mon 23 Nov 2026: holiday, Labor Thanksgiving Day
- [ ] Thu 31 Dec 2026: holiday, Market Holiday
- [ ] Fri 01 Jan 2027: holiday, New Year's Day
- [ ] Sat 02 Jan 2027: holiday, Market Holiday
- [ ] Sun 03 Jan 2027: holiday, Market Holiday
- [ ] Mon 11 Jan 2027: holiday, Coming of Age Day
- [ ] Thu 11 Feb 2027: holiday, National Foundation Day
- [ ] Tue 23 Feb 2027: holiday, Emperor's Birthday
- [ ] Sun 21 Mar 2027: holiday, Vernal Equinox
- [ ] Mon 22 Mar 2027: holiday, Vernal Equinox (Mar. 21) observed
- [ ] Thu 29 Apr 2027: holiday, Showa Day
- [ ] Mon 03 May 2027: holiday, Constitution Memorial Day
- [ ] Tue 04 May 2027: holiday, Greenery Day
- [ ] Wed 05 May 2027: holiday, Children's Day
- [ ] Mon 19 Jul 2027: holiday, Marine Day
- [ ] Wed 11 Aug 2027: holiday, Mountain Day
- [ ] Mon 20 Sep 2027: holiday, Respect for the Aged Day
- [ ] Thu 23 Sep 2027: holiday, Autumnal Equinox
- [ ] Mon 11 Oct 2027: holiday, Sports Day
- [ ] Wed 03 Nov 2027: holiday, Culture Day
- [ ] Tue 23 Nov 2027: holiday, Labor Thanksgiving Day
- [ ] Fri 31 Dec 2027: holiday, Market Holiday

Source: <https://www.jpx.co.jp/english/equities/trading/domestic/01.html>

- [ ] Regular schedule from 2026-01-01 (open-ended), ISO weekdays 1,2,3,4,5: Order acceptance (morning) 08:00–09:00; Morning session 09:00–11:30; Lunch break 11:30–12:30; Order acceptance (afternoon) 12:05–12:30; Afternoon session 12:30–15:30

**Missing or not confirmed**

- **Closing auction.** The JPX Trading Hours page does not mention one, so none is recorded.

## All exchanges

- Assumption to confirm: each schedule's effective_from is the start of its coverage. The sources describe current hours; they do not say the hours were unchanged for the whole range.
