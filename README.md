<div dir="rtl">

# مولّد جدول الورديات

**برنامج ديسكتوب بيعمل جدول الورديات الأسبوعي لفريق كامل في أقل من ثانية.**
بيلتزم بعدد كل وردية في كل يوم للذكور والإناث، واللي طلب الأول ليه الأولوية، وكل موظف ياخد يوم راحة.
والنتيجة بتطلع ملف Excel منسّق.

في الكول سنتر، التيم ليدر بيعمل جدول الأسبوع بإيده. عنده حوالي 30 موظف و15 وردية، وكل وردية ليها عدد
مطلوب كل يوم للذكور وعدد للإناث. وفوق ده كله طلبات: إجازة، راحة في يوم معيّن، وردية بعينها. والطلبات
بتتعارض. الشغل ده بياخد ساعات، وغلطة واحدة بتبوّظ يوم كامل.

البرنامج بيعمل ده لوحده: **29 موظف × 7 أيام، و23 طلب (اتنفذ منهم 16، والـ 7 الباقيين متوضح سبب رفضهم)، في
أقل من عُشر ثانية.**

<p align="center"><img src="docs/images/demo.gif" width="90%" alt="البرنامج وهو شغال"></p>

## تحميل

**[حمّل ShiftScheduler.exe](https://github.com/ahmedsalah-analyst/shift-schedule-generator/releases/latest)**
— ملف واحد لويندوز (23 ميجا)، مش محتاج Python ولا تثبيت. افتحه، ودوس «جرّب ببيانات تجريبية».

## بيعمل إيه

**① المطلوب:** بتكتب عدد كل وردية لكل يوم (ذكور / إناث).
- أسماء الورديات والراحة والإجازات **بتاعتك** («08:00 - 16:00»، «Morning»، «OFF»، «راحة»، «سنوي»…). كل صف
  ليه نوع: وردية، أو راحة أسبوعية، أو إجازة.
- صف **«المتبقي»** ثابت تحت الجدول وبيتحسب وانت بتكتب: لكل يوم ونوع لازم الموظفين = الورديات + الراحة +
  الإجازات بالظبط. لو فيه فرق، الخانة بتحمر ولوحة «المراجعة» بتقولك فين، ولو دوست عليها بتوديك للخانة.
- الراحة الأسبوعية: أماكن الراحة في الأسبوع لازم تساوي عدد الموظفين، عشان كل واحد ياخد يوم.
- **أرقام الإجازات مش بتتكتب**: بتتحسب من الطلبات، عشان محدش ياخد إجازة ماطلبهاش.

**② الموظفين:** الكود والاسم والنوع، وأي أعمدة تانية في ملفك (التيم ليدر، الإيميل…) بتطلع زي ما هي.

**③ الطلبات:** الترتيب هو الأولوية. لو الملف فيه «تاريخ الطلب» بيترتّب بيه، وإلا بترتيب الصفوف.
بعد التوزيع كل طلب بيبان جنبه «اتنفذ» أو «متنفذش» والسبب:

| السبب | مثال |
|---|---|
| الوردية اتملت بطلبات أقدم | «17:00 - 00:00» يوم السبت اتملت بطلبات أقدم |
| الموظف خد راحته بطلب أقدم | الموظف خد راحته الأسبوعية يوم الأحد بطلب أقدم |
| الوردية مش مطلوبة | «08:00 - 15:00» مش مطلوبة يوم الاثنين للنوع ده |
| طلب مكرر | طلب مكرر لنفس اليوم — اتاخد الأقدم |
| مينفعش مع اللي قبله | مينفعش مع الطلبات الأقدم وقواعد الجدول |

**④ الجدول:** تقدر تغيّر أي خانة بإيدك، وجدول التغطية (الموجود / المطلوب) بيتحدّث فوراً ويوريك أي مشكلة
بالأحمر. وزرار «نسخة تانية» بيدّيك توزيع مختلف بنفس القواعد.

**Excel في الناحيتين:**
- **قالب جاهز:** بتحدد عدد الذكور والإناث وأسماء الورديات، والبرنامج يعمل ملف منسّق فيه قوائم اختيار وعدّاد
  «المتبقي» بمعادلات بتتحدّث وانت بتكتب في Excel نفسه.
- **استيراد:** بتختار شيت الموظفين وشيت المطلوب وشيت الطلبات، والبرنامج بيقترحهم لوحده. بيفهم العناوين
  بالعربي والإنجليزي، والأيام بأي شكل («Sat»، «السبت»، «Saturday»)، والنوع («M»، «ذكر»، «male»).
  وبيقرا كمان الشكل القديم اللي مفيهوش عمود «النوع»، وبيخمّن نوع كل صف وينبّهك.
- **تصدير:** 3 شيتات: الجدول بالألوان، والتغطية، والطلبات وسبب كل رفض.

**عربي وإنجليزي:** الواجهة كلها والملفات والرسائل، وبتتحوّل من زرار من غير ما البيانات تضيع.

## صور

<p align="center"><img src="docs/images/required.png" width="90%" alt="المطلوب وعدّاد المتبقي"></p>
<p align="center"><img src="docs/images/unbalanced.png" width="90%" alt="رقم زيادة: المتبقي بيحمر والمراجعة بتقول فين"></p>
<p align="center"><img src="docs/images/schedule.png" width="90%" alt="الجدول والتغطية"></p>
<p align="center"><img src="docs/images/manual_edit.png" width="90%" alt="تعديل يدوي عمل مشكلة في التغطية"></p>
<p align="center"><img src="docs/images/requests.png" width="90%" alt="الطلبات وسبب كل رفض"></p>
<p align="center"><img src="docs/images/schedule_en.png" width="90%" alt="English interface"></p>

## إزاي بيوزّع

- **المحرّك:** بايثون بس، من غير مكتبات خارجية. الذكور والإناث كل واحد لوحده، والحاجة الوحيدة اللي بتربط
  الأيام ببعض هي الراحة الأسبوعية. فالبرنامج بيوزّع أيام الراحة الأول كـ **تدفّق أقصى** (max-flow): كل
  موظف محتاج يوم، وكل يوم فيه عدد أماكن راحة، والموظف مايترحش يوم هو متثبّت فيه على حاجة تانية. لو كل
  الأماكن اتملت يبقى فيه جدول. وبعدين كل يوم لوحده، الباقيين بيتوزّعوا على الأماكن الفاضية في الورديات.
  والأرقام بتطلع مظبوطة دايماً لأن البرنامج اتأكد قبلها إن الموظفين = الورديات + الراحة + الإجازات.
- **اتأكدت منه** قدام OR-Tools CP-SAT على 400 فريق عشوائي: نفس قرار كل طلب بالظبط. وده خلّى الـ exe ينزل من
  80 ميجا لـ 23.
- **«اللي طلب الأول»:** الطلبات بتتجرّب واحد واحد بالترتيب. كل طلب بيتقبل لو الجدول لسه ممكن مع كل
  الطلبات اللي اتقبلت قبله، وإلا بيترفض بالسبب المناسب. فطلب متأخر مستحيل ياخد مكان طلب أقدم.
- **قبل التوزيع** البرنامج بيتأكد إن الأرقام مظبوطة، وبيقولك فين المشكلة بالظبط بدل «مفيش حل».
- **النتيجة ثابتة:** نفس الملف بيدّي نفس الجدول. و«نسخة تانية» بتغيّر الـ seed بس.

## التشغيل من الكود

</div>

```bash
pip install -r requirements-dev.txt

python run_app.py                       # البرنامج
python tools/make_sample.py             # بيانات تجريبية (وهمية)
python -m shift_scheduler build "sample_data/فريق_تجريبي.xlsx" -o الجدول.xlsx     # من سطر الأوامر
python -m shift_scheduler template -m 14 -f 15 -o قالب.xlsx
python -m pytest                        # الاختبارات (39)
pyinstaller ShiftScheduler.spec --noconfirm                                       # dist/ShiftScheduler.exe
```

<div dir="rtl">

## الاختبارات

39 اختبار:
- **المحرّك:** الأرقام المظبوطة بتتحل والغلط بيتشرح، و«اللي طلب الأول» بأسبابه، وراحة واحدة لكل موظف،
  والإجازة من الطلبات بس، والطلب اللي يمنع الراحة بيترفض «تعارض»، ونفس الـ seed بيدّي نفس الجدول، وأي seed
  بيدّي جدول سليم.
- **Excel:** القالب ومعادلاته، والاستيراد (بما فيه الشكل القديم من غير عمود النوع)، والتصدير، وسطر الأوامر.
- **الواجهة:** بتتشغل من غير شاشة: العدّاد الحي، ومنع التوزيع لما الأرقام غلط، والتعديل اليدوي والتغطية،
  والحفظ والفتح تاني من غير ما حاجة تتغير، وتغيير اللغة، وفحص الـ exe.

## البنية

</div>

```
shift_scheduler/      المحرّك (من غير واجهة)
  model.py            الموظفين، والصفوف (وردية / راحة / إجازة)، والطلبات، والنتيجة
  validate.py         التحقق من الأرقام قبل التوزيع
  solve.py            الراحة بـ max-flow + «اللي طلب الأول» + check() للتعديل اليدوي
  excel_io.py         القراءة، والقالب، والتصدير
  i18n.py             الرسائل بالعربي والإنجليزي
shift_app/            الواجهة (PySide6)
tools/                البيانات الوهمية، والأيقونة، وصور الـ README
tests/
```

<div dir="rtl">

## الحدود

- فريق واحد في كل تشغيل، وأسبوع ثابت من السبت للجمعة.
- مفيش قواعد راحة بين الورديات، ولا توزيع عادل للورديات المتأخرة، ولا ثبات للوردية على مدار الأسبوع. ده
  مقصود: الورديات بتتغير كل يوم عادي.
- كل البيانات في المشروع **وهمية** (أسامي وأكواد متولّدة).

**الترخيص:** MIT.

</div>

---

## English

**A desktop app that builds a team's weekly shift schedule in under a second.** It meets the exact headcount of every shift on every day for male and female staff, gives earlier requests priority, gives everyone a weekly day off, and exports a formatted Excel file.

**[Download ShiftScheduler.exe](https://github.com/ahmedsalah-analyst/shift-schedule-generator/releases/latest)** (Windows, single 23 MB file, no install). Open it and press "Try the sample team".

- **Your own shift and leave names.** Each requirement row is a shift, the weekly day off, or a leave type.
- **Live "Remaining" counter.** For every day and gender, employees must equal shifts + day off + leave. A checks panel lists each mismatch and jumps to the cell.
- **Leave is counted from the requests,** so nobody gets leave they did not ask for.
- **First come, first served.** Requests are tried one by one in order; each is kept only if a full schedule still exists with every earlier accepted request. Each refused request shows its reason (filled by earlier requests, day off already taken, not needed for this gender, conflict, duplicate…).
- **Pure-Python engine.** Per gender, the weekly days off are the only link between days, so they are placed as a max-flow (employees → days); each day's remaining staff then fill the open shift slots. Checked against OR-Tools CP-SAT on 400 random teams with identical decisions, and it shrank the exe from 80 MB to 23 MB.
- **Editable result** with live coverage (placed / needed). "Another version" gives a different schedule under the same rules.
- **Excel both ways:** a ready template with drop-downs and live formulas, import from existing files (Arabic or English headers, even the old layout without a type column), and a 3-sheet export.
- **Arabic and English** UI, files and messages, switchable without losing data.
- **Fake data only.** On the sample team it schedules 29 employees × 7 days and grants 16 of 23 requests in under 0.1 s.
- **39 tests** for the engine, Excel I/O, the GUI (headless) and the exe self-test.

Run from source: `pip install -r requirements-dev.txt`, then `python run_app.py`.

**License:** MIT.
