# X-Powers

Datasheets of the PMIC of the uConsole, the AXP228, and of its kin. Taken
on 2026-10-24. X-Powers publishes none; these are copies from mirrors. A
file is kept as it came; only its name is changed. `text/`: each PDF as
text, made with `pdftotext -layout`, for grep. The text of the Chinese
copy lacks the glyphs of its font; the register tables survive.

The datasheets of the AXP228, AXP221 and AXP223 describe the gauge
registers B8, B9, E0, E1, E6 (and E8, E9, EC for the AXP223) only. The
AXP288C datasheet also describes the OCV table C0..DF with the voltage of
each point, RDC (BA:BB), OCV (BC:BD), the coulomb counter (E2:E3) and the
percentages E4, E5. It is the same gauge family; that the AXP228 has the
same table is an assumption (notes/battery-gauge.md).

| file | origin |
|---|---|
| axp228-v1.1.pdf | https://www.enimac.si/images/pdf/AXP228.pdf: AXP228 datasheet, revision 1.1, 2013-01-06, 52 pages |
| axp228-2016-pages-1-4.pdf | https://static.chipdip.ru/lib/291/DOC006291342.pdf: the first 4 pages of an AXP228 datasheet of 2016, from alldatasheet; the rest is not in it |
| axp221-v1.2-cn.pdf | https://monitor.espec.ws/download.php?id=154987: AXP221 datasheet, revision 1.2, 2013-03-26, in Chinese |
| axp223-v1.1-en.pdf | http://dl.linux-sunxi.org/AXP/AXP223-en.pdf, through https://web.archive.org/web/20191109065309id_/ (linux-sunxi refuses scripts): AXP223 datasheet, revision 1.1, 2013-11-28 |
| axp223-2015-v1.0-en.pdf | https://linux-sunxi.org/images/e/e5/AXP223_Datasheet_V1.0_en.pdf, through https://web.archive.org/web/20250523044058id_/: AXP223 datasheet of 2015-05-25, revision 1.0 |
| axp288c-v1.0.pdf | https://dl.radxa.com/rockpix/docs/hw/AXP288C-X-Powers.pdf: AXP288C datasheet, version 1.0, 2014; section 9.7 Fuel Gauge, table 9-45, registers B8..EB |
