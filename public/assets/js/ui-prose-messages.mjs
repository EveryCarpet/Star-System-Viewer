// Supplemental UI prose and diagnostic translations. Human language review pending.
export const proseMessages = {
  "Local DE440s kernel not found.": [
    "لم يُعثر على ملف DE440s المحلي.",
    "未找到本地 DE440s 内核。",
    "Noyau DE440s local introuvable.",
    "Локальное ядро DE440s не найдено.",
    "No se encontró el núcleo local DE440s."
  ],
  "Local DE440s kernel integrity check failed.": [
    "فشل التحقق من سلامة ملف DE440s المحلي.",
    "本地 DE440s 内核完整性检查失败。",
    "La vérification d’intégrité du noyau DE440s local a échoué.",
    "Проверка целостности локального ядра DE440s завершилась ошибкой.",
    "Falló la verificación de integridad del núcleo local DE440s."
  ],
  "DE440s does not supply every requested physical center; no barycenter substitution was made.": [
    "لا يوفّر DE440s جميع مراكز الأجرام المطلوبة؛ ولم يُستبدل أيٌّ منها بمركز كتلة نظام.",
    "DE440s 无法提供所请求的全部天体中心；未以系统质心替代。",
    "DE440s ne fournit pas tous les centres physiques demandés ; aucun barycentre n’a été substitué.",
    "DE440s не предоставляет все запрошенные физические центры; подстановки барицентров не было.",
    "DE440s no proporciona todos los centros físicos solicitados; no se sustituyó ninguno por un baricentro."
  ],
  "The requested epoch is outside DE440s kernel coverage.": [
    "الحقبة المطلوبة خارج النطاق الزمني لملف DE440s.",
    "请求的历元超出 DE440s 内核覆盖范围。",
    "L’époque demandée est hors de la couverture du noyau DE440s.",
    "Запрошенная эпоха вне диапазона покрытия ядра DE440s.",
    "La época solicitada queda fuera de la cobertura del núcleo DE440s."
  ],
  "Local UTC-to-TDB conversion failed.": [
    "فشل التحويل المحلي من UTC إلى TDB.",
    "本地 UTC 到 TDB 的转换失败。",
    "La conversion locale d’UTC en TDB a échoué.",
    "Локальное преобразование UTC в TDB завершилось ошибкой.",
    "Falló la conversión local de UTC a TDB."
  ],
  "Local DE440s evaluation failed.": [
    "فشل الحساب المحلي باستخدام DE440s.",
    "本地 DE440s 计算失败。",
    "Le calcul local avec DE440s a échoué.",
    "Локальный расчёт по DE440s завершился ошибкой.",
    "Falló el cálculo local con DE440s."
  ],
  "The approximate provider was used: {reason}": [
    "استُخدم المزوّد التقريبي: {reason}",
    "已使用近似模型提供程序：{reason}",
    "Le fournisseur approximatif a été utilisé : {reason}",
    "Использован приближённый поставщик данных: {reason}",
    "Se utilizó el proveedor aproximado: {reason}"
  ],
  "Loading {language}...": ["جارٍ تحميل {language}...", "正在加载{language}...", "Chargement de {language}...", "Загрузка: {language}...", "Cargando {language}..."],
  "Could not load {language}; keeping {current}. Try again.": ["تعذر تحميل {language}؛ ستبقى الواجهة بلغة {current}. حاول مرة أخرى.", "无法加载{language}；继续使用{current}。请重试。", "Impossible de charger {language} ; la langue actuelle ({current}) est conservée. Réessayez.", "Не удалось загрузить язык {language}; сохранён текущий язык: {current}. Повторите попытку.", "No se pudo cargar {language}; se mantiene {current}. Inténtalo de nuevo."],
  "Retry language": ["إعادة محاولة تحميل اللغة", "重试加载语言", "Réessayer le chargement", "Повторить загрузку языка", "Reintentar la carga del idioma"],
  "Map": ["الخريطة", "地图", "Carte", "Карта", "Mapa"],
  "Controls": ["عناصر التحكم", "控制", "Commandes", "Управление", "Controles"],
  "Satellite overlay disabled in public-preview mode. Inspect cached satellites in the public catalog instead.": [
    "عرض الأقمار الاصطناعية على الخريطة معطل في وضع المعاينة العامة. يمكنك فحص الأقمار المخزنة مؤقتاً في الفهرس العام بدلاً من ذلك.",
    "公共预览模式下已禁用卫星叠加层。请改在公共目录中查看已缓存的卫星。",
    "La superposition des satellites est désactivée en mode aperçu public. Consultez les satellites en cache dans le catalogue public.",
    "Слой спутников отключён в режиме публичного просмотра. Просматривайте кэшированные спутники в публичном каталоге.",
    "La capa de satélites está desactivada en el modo de vista previa pública. Consulta los satélites en caché en el catálogo público."
  ],
  "Original diagnostic (verbatim)": [
    "النص التشخيصي الأصلي (حرفياً)",
    "原始诊断信息（原文）",
    "Diagnostic original (texte exact)",
    "Исходное сообщение (дословно)",
    "Diagnóstico original (texto literal)"
  ],
  "SSV translation; original source text is available below.": [
    "ترجمة SSV؛ النص الأصلي متاح أدناه.",
    "SSV 翻译；下方可查看原始文本。",
    "Traduction SSV ; le texte source est disponible ci-dessous.",
    "Перевод SSV; исходный текст доступен ниже.",
    "Traducción de SSV; el texto original está disponible abajo."
  ],
  "Partial translation; unrecognized text remains in the original language.": [
    "ترجمة جزئية؛ يبقى النص غير المعروف بلغته الأصلية.",
    "部分翻译；未识别的文本保留原语言。",
    "Traduction partielle ; le texte non reconnu conserve sa langue d’origine.",
    "Частичный перевод; нераспознанный текст оставлен на исходном языке.",
    "Traducción parcial; el texto no reconocido conserva su idioma original."
  ],
  "Translation unavailable for this diagnostic; original text is shown.": [
    "لا تتوفر ترجمة لهذا التشخيص؛ يُعرض النص الأصلي.",
    "此诊断信息尚无翻译；显示原文。",
    "Traduction indisponible pour ce diagnostic ; le texte original est affiché.",
    "Перевод этого сообщения недоступен; показан исходный текст.",
    "No hay traducción para este diagnóstico; se muestra el texto original."
  ],
  "Known diagnostic translations retain their original text. Official names and your notes remain unchanged. Human language review is pending.": [
    "تحتفظ ترجمات التشخيصات المعروفة بنصوصها الأصلية. تبقى الأسماء الرسمية وملاحظاتك دون تغيير. المراجعة اللغوية البشرية لم تتم بعد.",
    "已翻译的诊断信息保留原文。官方名称和您的笔记保持不变。尚待人工语言审核。",
    "Les diagnostics traduits conservent leur texte original. Les noms officiels et vos notes restent inchangés. La révision linguistique humaine reste à faire.",
    "У переведённых сообщений сохраняется оригинал. Официальные названия и ваши заметки не меняются. Проверка переводов человеком ещё не выполнена.",
    "Los diagnósticos traducidos conservan el original. Los nombres oficiales y sus notas no cambian. La revisión lingüística humana está pendiente."
  ],
  "Scientific limits": [
    "الحدود العلمية",
    "科学局限",
    "Limites scientifiques",
    "Научные ограничения",
    "Limitaciones científicas"
  ],
  "In the approximate model, Earth means the Earth-Moon barycenter, not Earth's center; the Moon remains cached. Opt-in DE440s can supply separate Earth and Moon centers. Requests containing unsupported physical centers fall back together; system barycenters are not substituted for physical centers.": [
    "في النموذج التقريبي، تعني الأرض مركز كتلة الأرض والقمر، وليس مركز الأرض؛ وتظل بيانات القمر مخزنة مؤقتًا. يمكن لـ DE440s، عند تفعيله صراحةً، توفير مركزي الأرض والقمر كلًّا على حدة. الطلبات التي تتضمن مراكز أجرام غير مدعومة تعود بأكملها إلى النموذج البديل؛ ولا تُستبدل مراكز الأجرام بمراكز كتلة الأنظمة.",
    "在近似模型中，“地球”表示地月质心，而非地球中心；月球仍使用缓存数据。显式启用的 DE440s 可分别提供地球和月球中心。请求中若包含不受支持的天体中心，整个请求都会回退；不会以系统质心替代天体中心。",
    "Dans le modèle approximatif, « Terre » désigne le barycentre Terre-Lune, pas le centre de la Terre ; la Lune reste en cache. DE440s, activé explicitement, peut fournir séparément les centres de la Terre et de la Lune. Les requêtes contenant des centres physiques non pris en charge basculent intégralement vers le modèle de secours ; aucun barycentre de système ne remplace un centre physique.",
    "В приближённой модели «Земля» означает барицентр Земля-Луна, а не центр Земли; данные Луны остаются кэшированными. Явно включённый DE440s может отдельно выдавать центры Земли и Луны. Если запрос содержит неподдерживаемые физические центры, весь запрос переходит на резервную модель; барицентры систем не подставляются вместо физических центров.",
    "En el modelo aproximado, Tierra significa el baricentro Tierra-Luna, no el centro terrestre; la Luna conserva sus datos en caché. DE440s, activado explícitamente, puede proporcionar los centros de la Tierra y la Luna por separado. Las solicitudes con centros físicos no disponibles recurren íntegramente al modelo alternativo; no se sustituyen centros físicos por baricentros de sistemas."
  ],  "The public catalog uses locally cached CelesTrak orbital elements and SGP4. Positions more than seven days from the element epoch are currently refused; closer does not guarantee accuracy. Missing elements, decayed objects and withheld data can leave a record without a point.": [
    "يستخدم الفهرس العام عناصر مدارية من CelesTrak مخزنة محلياً ونموذج SGP4. تُرفض حالياً المواقع التي تبعد أكثر من سبعة أيام عن حقبة العناصر؛ والقرب الزمني لا يضمن الدقة. قد تبقى السجلات دون نقطة بسبب غياب العناصر أو عودة الأجسام إلى الغلاف الجوي أو حجب البيانات.",
    "公共目录使用本地缓存的 CelesTrak 轨道根数和 SGP4。目前不计算距根数历元超过七天的位置；时间更近也不保证精度。缺失根数、已陨落物体或未公开数据可能使记录没有位置点。",
    "Le catalogue public utilise des éléments orbitaux CelesTrak en cache local et SGP4. Les positions à plus de sept jours de l’époque des éléments sont actuellement refusées ; une date plus proche ne garantit pas l’exactitude. Des éléments absents, une rentrée atmosphérique ou des données non divulguées peuvent laisser une fiche sans point.",
    "Открытый каталог использует локальный кэш орбитальных элементов CelesTrak и SGP4. Расчёты более чем за семь дней от эпохи элементов сейчас отклоняются; меньший интервал не гарантирует точность. Отсутствие элементов, сход с орбиты или закрытые данные могут оставить запись без точки.",
    "El catálogo público usa elementos orbitales de CelesTrak almacenados localmente y SGP4. Actualmente se rechazan posiciones a más de siete días de la época de los elementos; una fecha más cercana no garantiza precisión. La falta de elementos, las reentradas y los datos no divulgados pueden dejar una ficha sin punto."
  ],
  "A locally installed planetary ephemeris can calculate dates inside its supported interval without downloading a position every time. Satellite elements and cached snapshots have separate age limitations. The public website requires its server; a fully packaged offline installer is not available yet.": [
    "يمكن لبيانات فلكية كوكبية مثبتة محلياً حساب المواقع ضمن مجالها الزمني المدعوم دون تنزيل موقع في كل مرة. للعناصر المدارية واللقطات المخزنة حدود عمر منفصلة. يتطلب الموقع العام خادمه؛ ولا تتوفر بعد حزمة تثبيت كاملة للعمل دون اتصال.",
    "本地安装的行星星历可在支持的时间范围内计算位置，无须每次下载。卫星根数和缓存快照各有时效限制。公共网站依赖服务器；目前尚无完整的离线安装包。",
    "Une éphéméride planétaire installée localement calcule les dates de son intervalle sans télécharger chaque position. Les éléments des satellites et les instantanés en cache ont leurs propres limites d’ancienneté. Le site public nécessite son serveur ; aucun installateur hors ligne complet n’est encore disponible.",
    "Локальные планетные эфемериды позволяют выполнять расчёты в поддерживаемом интервале без загрузки каждой позиции. Для элементов спутников и снимков кэша действуют отдельные ограничения давности. Публичному сайту нужен сервер; готового автономного установщика пока нет.",
    "Una efeméride planetaria instalada localmente calcula fechas dentro de su intervalo sin descargar cada posición. Los elementos de satélites y las instantáneas tienen límites de antigüedad propios. El sitio público necesita su servidor; aún no hay un instalador completo sin conexión."
  ],
  "Planetary calculations and supplemental vectors:": [
    "الحسابات الكوكبية والمتجهات الإضافية:",
    "行星计算和补充向量：",
    "Calculs planétaires et vecteurs supplémentaires :",
    "Планетные расчёты и дополнительные векторы:",
    "Cálculos planetarios y vectores suplementarios:"
  ],
  "and": [
    "و",
    "和",
    "et",
    "и",
    "y"
  ],
  ". Selected small-body metadata uses": [
    ". تستخدم البيانات الوصفية لبعض الأجرام الصغيرة",
    "。部分小天体元数据使用",
    ". Les métadonnées de certains petits corps utilisent",
    ". Метаданные отдельных малых тел используют",
    ". Los metadatos de algunos cuerpos menores usan"
  ],
  ". Individual records identify additional sources.": [
    ". تحدد السجلات الفردية المصادر الإضافية.",
    "。各条记录注明其他来源。",
    ". Chaque fiche indique ses sources supplémentaires.",
    ". Дополнительные источники указаны в отдельных записях.",
    ". Cada ficha identifica sus fuentes adicionales."
  ],
  "Moon texture:": [
    "نسيج القمر:",
    "月球纹理：",
    "Texture lunaire :",
    "Текстура Луны:",
    "Textura lunar:"
  ],
  ". Visualization by Ernie Wright; based on LRO instrument-team data. SSV uses an optimized derivative. This imagery is a visualization product, not a substitute for scientific source imagery or elevation measurements.": [
    ". التصوير من إعداد Ernie Wright اعتماداً على بيانات فرق أجهزة LRO. يستخدم SSV نسخة مشتقة محسّنة. هذه الصور منتج بصري، وليست بديلاً عن الصور العلمية الأصلية أو قياسات الارتفاع.",
    "。可视化由 Ernie Wright 制作，基于 LRO 仪器团队数据。SSV 使用优化的衍生版本。此影像用于可视化，不能替代科学原始影像或高程测量。",
    ". Visualisation par Ernie Wright, à partir des données des équipes instrumentales LRO. SSV utilise une version dérivée optimisée. Ce produit visuel ne remplace ni les images scientifiques sources ni les mesures d’altitude.",
    ". Визуализация Ernie Wright основана на данных команд приборов LRO. SSV использует оптимизированную производную версию. Эти изображения служат визуализации, а не заменяют научные исходные снимки или измерения высот.",
    ". Visualización de Ernie Wright basada en datos de los equipos instrumentales de LRO. SSV usa una versión derivada optimizada. Estas imágenes son un producto visual, no un sustituto de imágenes científicas originales ni de mediciones de elevación."
  ],
  "Official lunar names:": [
    "الأسماء القمرية الرسمية:",
    "官方月球地名：",
    "Noms lunaires officiels :",
    "Официальные лунные названия:",
    "Nombres lunares oficiales:"
  ],
  ". Names are separate from imagery and are not invented by SSV.": [
    ". الأسماء منفصلة عن الصور ولا يختلقها SSV.",
    "。名称与影像分离，并非由 SSV 编造。",
    ". Les noms sont séparés de l’imagerie et ne sont pas inventés par SSV.",
    ". Названия отделены от изображений и не придуманы SSV.",
    ". Los nombres están separados de las imágenes y no son inventados por SSV."
  ],
  "Public artificial-object records and orbital elements:": [
    "سجلات الأجسام الاصطناعية العامة والعناصر المدارية:",
    "公开的人造物体记录和轨道根数：",
    "Fiches publiques d’objets artificiels et éléments orbitaux :",
    "Открытые записи искусственных объектов и орбитальные элементы:",
    "Registros públicos de objetos artificiales y elementos orbitales:"
  ],
  ", subject to the provider's": [
    "، مع الالتزام بسياسة المزوّد الخاصة بـ",
    "，须遵守提供方的",
    ", conformément à la politique du fournisseur :",
    "; применяется политика поставщика:",
    ", sujetos a la política del proveedor:"
  ],
  "usage policy": [
    "الاستخدام",
    "使用政策",
    "politique d’utilisation",
    "политика использования",
    "política de uso"
  ],
  "Software foundations include Python, FastAPI, SQLite, Skyfield, jplephem, NumPy and SGP4. The secondary frontend uses React, TypeScript, Three.js and Vite. Their respective licenses apply; this acknowledgment does not replace required license notices.": [
    "تشمل أسس البرنامج Python وFastAPI وSQLite وSkyfield وjplephem وNumPy وSGP4. تستخدم الواجهة الثانوية React وTypeScript وThree.js وVite. تسري تراخيصها؛ ولا يغني هذا الإقرار عن إشعارات الترخيص المطلوبة.",
    "软件基础包括 Python、FastAPI、SQLite、Skyfield、jplephem、NumPy 和 SGP4。另一个前端使用 React、TypeScript、Three.js 和 Vite。各自的许可证仍适用；此致谢不替代必需的许可声明。",
    "Le logiciel repose notamment sur Python, FastAPI, SQLite, Skyfield, jplephem, NumPy et SGP4. L’interface secondaire utilise React, TypeScript, Three.js et Vite. Leurs licences respectives s’appliquent ; cette mention ne remplace pas les notices obligatoires.",
    "Программная основа включает Python, FastAPI, SQLite, Skyfield, jplephem, NumPy и SGP4. Дополнительный интерфейс использует React, TypeScript, Three.js и Vite. Действуют соответствующие лицензии; это упоминание не заменяет обязательные уведомления.",
    "La base del software incluye Python, FastAPI, SQLite, Skyfield, jplephem, NumPy y SGP4. La interfaz secundaria usa React, TypeScript, Three.js y Vite. Se aplican sus respectivas licencias; este reconocimiento no sustituye los avisos obligatorios."
  ],
  "SSV is independent and is not affiliated with or endorsed by OpenAI or the data providers named here. Source attribution does not grant rights to every linked asset; redistribution terms and bundled software notices must be reviewed for each release.": [
    "SSV مستقل وغير تابع لـ OpenAI أو لمزوّدي البيانات المذكورين هنا ولا يحظى بتأييدهم. لا يمنح ذكر المصادر حقوقاً في كل أصل مرتبط؛ يجب مراجعة شروط إعادة التوزيع وإشعارات البرامج المرفقة لكل إصدار.",
    "SSV 独立运作，与 OpenAI 或此处列出的数据提供方没有隶属关系，也未获其背书。注明来源不代表获得所有链接素材的使用权；每次发布都须核查再分发条款和随附软件声明。",
    "SSV est indépendant, sans affiliation ni approbation d’OpenAI ou des fournisseurs cités. L’attribution ne confère pas de droits sur tous les fichiers liés ; les conditions de redistribution et les notices logicielles doivent être vérifiées à chaque version.",
    "SSV независим и не связан с OpenAI или перечисленными поставщиками данных и не одобрен ими. Указание источника не даёт прав на все материалы по ссылкам; условия распространения и уведомления ПО нужно проверять для каждого выпуска.",
    "SSV es independiente y no está afiliado ni respaldado por OpenAI o los proveedores citados. La atribución no otorga derechos sobre todos los recursos enlazados; deben revisarse las condiciones de redistribución y los avisos de software en cada versión."
  ],
  "Prepare and download a report below for later sharing. Nothing is submitted or sent to anyone. Drafts are not saved when you close this page.": [
    "أعدّ تقريراً أدناه ونزّله لمشاركته لاحقاً. لا يُرسل شيء إلى أي جهة. لا تُحفظ المسودات عند إغلاق هذه الصفحة.",
    "在下方填写并下载报告，以便稍后分享。不会向任何人提交或发送内容。关闭页面后草稿不会保存。",
    "Préparez et téléchargez un rapport ci-dessous pour le partager plus tard. Rien n’est transmis à qui que ce soit. Les brouillons ne sont pas conservés à la fermeture de cette page.",
    "Подготовьте и скачайте отчёт ниже, чтобы поделиться им позже. Ничего никому не отправляется. При закрытии страницы черновики не сохраняются.",
    "Prepare y descargue un informe abajo para compartirlo después. No se envía nada a nadie. Los borradores no se guardan al cerrar esta página."
  ],
  "JavaScript is needed for the local report exporter. You can still write down what happened, how to repeat it, and what you expected.": [
    "يتطلب تصدير التقرير المحلي JavaScript. لا يزال بإمكانك تدوين ما حدث وكيفية تكراره وما كنت تتوقعه.",
    "本地报告导出器需要 JavaScript。您仍可记录发生了什么、如何复现以及预期结果。",
    "L’export local nécessite JavaScript. Vous pouvez toujours noter ce qui s’est passé, comment le reproduire et le résultat attendu.",
    "Для локального экспорта нужен JavaScript. Вы всё равно можете записать, что произошло, как это повторить и чего вы ожидали.",
    "La exportación local requiere JavaScript. Aun así puede anotar qué ocurrió, cómo reproducirlo y qué esperaba."
  ],
  "Source marks elements unavailable (NEA / NIE / NCE)": [
    "يشير المصدر إلى عدم توفر العناصر (NEA / NIE / NCE)",
    "来源标记根数不可用（NEA / NIE / NCE）",
    "Éléments signalés indisponibles par la source (NEA / NIE / NCE)",
    "Источник пометил элементы как недоступные (NEA / NIE / NCE)",
    "La fuente indica elementos no disponibles (NEA / NIE / NCE)"
  ],
  "Include historical records marked decayed": [
    "تضمين السجلات التاريخية الموسومة بالعودة إلى الغلاف الجوي",
    "包括标记为已陨落的历史记录",
    "Inclure les fiches historiques marquées comme rentrées dans l’atmosphère",
    "Включить исторические записи объектов, сошедших с орбиты",
    "Incluir registros históricos marcados como reentrados"
  ],
  "Earth-centered TEME frame. Drag to rotate; wheel to zoom; Reset view to fit. Distances share a linear kilometer scale. Earth is a transparent reference: paths behind it remain visible. The gold object marker is enlarged. No ground track or Earth-fixed orientation is implied.": [
    "إطار TEME متمركز حول الأرض. اسحب للتدوير واستخدم العجلة للتكبير وإعادة ضبط العرض لاحتواء المشهد. المسافات بمقياس خطي بالكيلومترات. الأرض مرجع شفاف تبقى المسارات خلفه مرئية. العلامة الذهبية مكبرة. لا يمثل ذلك مساراً أرضياً أو اتجاهاً ثابتاً بالنسبة للأرض.",
    "地心 TEME 参考系。拖动旋转，滚轮缩放，重置视图以适配。距离采用统一的线性千米比例。地球作为透明参考，后方路径仍可见。金色物体标记被放大。此图不表示地面轨迹或地固方向。",
    "Référentiel TEME géocentrique. Glissez pour tourner, utilisez la molette pour zoomer et réinitialisez pour cadrer. L’échelle des distances est linéaire en kilomètres. La Terre est transparente : les trajectoires derrière restent visibles. Le repère doré est agrandi. Aucun tracé au sol ni orientation terrestre fixe n’est implicite.",
    "Геоцентрическая система TEME. Перетаскивание вращает вид, колесо меняет масштаб, сброс вписывает сцену. Расстояния линейны и измеряются в километрах. Земля прозрачна: пути за ней видны. Золотой маркер увеличен. Наземная трасса и ориентация, связанная с Землёй, не подразумеваются.",
    "Marco TEME geocéntrico. Arrastre para girar, use la rueda para acercar y restablezca la vista para encuadrar. Las distancias usan una escala lineal en kilómetros. La Tierra es transparente: las trayectorias detrás siguen visibles. El marcador dorado está ampliado. No representa una traza terrestre ni una orientación fija a la Tierra."
  ],
  "Source:": [
    "المصدر:",
    "来源：",
    "Source :",
    "Источник:",
    "Fuente:"
  ],
  ". SGP4 gives an estimate, not a measured real-time fix. No orbital covariance is available here. Catalog downloads are limited to 12 hours; orbital downloads to two hours per object. This page does not infer withheld trajectories.": [
    ". يقدم SGP4 تقديراً، لا قياساً آنياً للموقع. لا تتوفر هنا مصفوفة تغاير مداري. يُسمح بتنزيل الفهرس مرة كل 12 ساعة والعناصر المدارية مرة كل ساعتين لكل جسم. لا تستنتج هذه الصفحة المسارات المحجوبة.",
    "。SGP4 提供估算，并非实时测得的位置。此处不提供轨道协方差。目录下载间隔至少为 12 小时；每个物体的轨道数据下载间隔至少为两小时。本页不会推断未公开的轨迹。",
    ". SGP4 fournit une estimation, pas une position mesurée en temps réel. Aucune covariance orbitale n’est disponible ici. Les téléchargements du catalogue sont espacés de 12 heures, ceux des orbites de deux heures par objet. Cette page ne déduit pas de trajectoires non divulguées.",
    ". SGP4 даёт оценку, а не измеренное положение в реальном времени. Ковариация орбиты здесь недоступна. Каталог загружается не чаще раза в 12 часов, орбитальные данные — раза в два часа на объект. Страница не восстанавливает скрытые траектории.",
    ". SGP4 ofrece una estimación, no una posición medida en tiempo real. Aquí no hay covarianza orbital. El catálogo se descarga como máximo cada 12 horas y los datos orbitales cada dos horas por objeto. Esta página no infiere trayectorias no divulgadas."
  ],
  "Calculated state.": [
    "حالة محسوبة.",
    "已计算的状态。",
    "État calculé.",
    "Рассчитанное состояние.",
    "Estado calculado."
  ],
  "Approximate calculated state.": [
    "حالة محسوبة تقريبية.",
    "近似计算状态。",
    "État calculé approximatif.",
    "Приближённое рассчитанное состояние.",
    "Estado calculado aproximado."
  ],
  "Update failed: retaining the previous calculation.": [
    "فشل التحديث: يُحتفظ بالحساب السابق.",
    "更新失败：保留上一次计算。",
    "Échec de l’actualisation : le calcul précédent est conservé.",
    "Обновление не удалось: сохранён предыдущий расчёт.",
    "Falló la actualización: se conserva el cálculo anterior."
  ],
  "Evaluated at {epoch}; not a live measurement.": [
    "حُسبت عند {epoch}؛ ليست قياساً آنياً.",
    "计算时刻为 {epoch}；并非实时测量。",
    "Évalué à {epoch} ; ce n’est pas une mesure en direct.",
    "Рассчитано на {epoch}; это не измерение в реальном времени.",
    "Evaluado en {epoch}; no es una medición en directo."
  ],
  "The clock can advance between calculations.": [
    "قد تتقدم الساعة بين الحسابات.",
    "时钟可能在两次计算之间继续前进。",
    "L’horloge peut avancer entre les calculs.",
    "Между расчётами часы могут идти вперёд.",
    "El reloj puede avanzar entre cálculos."
  ],
  "Cached offset / display approximation.": [
    "إزاحة مخزنة / تقريب للعرض.",
    "缓存偏移／显示近似。",
    "Décalage en cache / approximation d’affichage.",
    "Смещение из кэша / приближение для отображения.",
    "Desplazamiento en caché / aproximación visual."
  ],
  "Only the marker follows its parent; this is not a new orbital calculation.": [
    "تتبع العلامة وحدها الجسم الرئيسي؛ وليس ذلك حساباً مدارياً جديداً.",
    "只有标记跟随其母体；这不是新的轨道计算。",
    "Seul le repère suit son corps parent ; ce n’est pas un nouveau calcul orbital.",
    "Только маркер следует за родительским телом; это не новый орбитальный расчёт.",
    "Solo el marcador sigue a su cuerpo principal; no es un cálculo orbital nuevo."
  ],
  "Cached snapshot.": [
    "لقطة مخزنة.",
    "缓存快照。",
    "Instantané en cache.",
    "Снимок из кэша.",
    "Instantánea en caché."
  ],
  "Not recalculated when the simulation clock changes.": [
    "لا يُعاد حسابها عند تغير ساعة المحاكاة.",
    "模拟时钟变化时不会重新计算。",
    "Non recalculé lorsque l’horloge de simulation change.",
    "Не пересчитывается при изменении часов моделирования.",
    "No se recalcula al cambiar el reloj de simulación."
  ],
  "Scientific vector epoch: {epoch}.": [
    "حقبة المتجه العلمي: {epoch}.",
    "科学向量历元：{epoch}。",
    "Époque du vecteur scientifique : {epoch}.",
    "Эпоха научного вектора: {epoch}.",
    "Época del vector científico: {epoch}."
  ],
  "Cache ingestion is not the upstream source-update time.": [
    "وقت إدخال البيانات إلى الذاكرة المؤقتة ليس وقت تحديث المصدر.",
    "缓存入库时间不等于上游来源的更新时间。",
    "L’ingestion dans le cache n’est pas la date de mise à jour de la source.",
    "Время записи в кэш не равно времени обновления первоисточника.",
    "La incorporación a la caché no es la hora de actualización de la fuente."
  ],
  "Position unavailable. A catalog record alone does not locate an object.": [
    "الموقع غير متاح. لا يكفي سجل الفهرس وحده لتحديد موقع الجسم.",
    "位置不可用。仅有目录记录无法确定物体位置。",
    "Position indisponible. Une fiche de catalogue ne suffit pas à localiser un objet.",
    "Положение недоступно. Одна запись каталога не определяет местоположение объекта.",
    "Posición no disponible. Una ficha de catálogo no basta para ubicar un objeto."
  ],
  "Position unavailable at this inspection time. No marker is invented; the catalog record remains inspectable.": [
    "الموقع غير متاح في وقت الفحص هذا. لا تُختلق علامة؛ ويظل سجل الفهرس قابلاً للفحص.",
    "此检查时刻的位置不可用。不会编造标记；目录记录仍可查看。",
    "Position indisponible à l’heure inspectée. Aucun repère n’est inventé ; la fiche reste consultable.",
    "Положение на это время просмотра недоступно. Маркер не выдумывается; запись каталога доступна для изучения.",
    "Posición no disponible en este instante. No se inventa un marcador; la ficha sigue siendo consultable."
  ],
  "Propagated estimate at {epoch} from elements dated {sourceEpoch}.": [
    "تقدير ناتج عن نشر المدار عند {epoch} من عناصر مؤرخة في {sourceEpoch}.",
    "基于历元为 {sourceEpoch} 的根数，推算 {epoch} 时的位置。",
    "Estimation propagée à {epoch} à partir d’éléments datés de {sourceEpoch}.",
    "Расчётная оценка на {epoch} по элементам от {sourceEpoch}.",
    "Estimación propagada en {epoch} a partir de elementos fechados en {sourceEpoch}."
  ],
  "Not a live measurement or an accuracy guarantee; see the source warnings.": [
    "ليست قياساً آنياً ولا ضماناً للدقة؛ راجع تحذيرات المصدر.",
    "并非实时测量或精度保证；请参阅来源警告。",
    "Ni mesure en direct ni garantie d’exactitude ; consultez les avertissements de la source.",
    "Не является измерением в реальном времени или гарантией точности; см. предупреждения источника.",
    "No es una medición en directo ni una garantía de precisión; consulte las advertencias de la fuente."
  ],
  "Clock-driven {model} state evaluated at the listed vector epoch, which can lag the clock.": [
    "حالة {model} تتبع الساعة، محسوبة عند حقبة المتجه المبينة، وقد تتأخر عن الساعة.",
    "随时钟变化的 {model} 状态按列出的向量历元计算，可能落后于时钟。",
    "État {model} piloté par l’horloge, évalué à l’époque du vecteur indiqué, qui peut être en retard sur l’horloge.",
    "Состояние {model} связано с часами и рассчитано на указанную эпоху вектора, которая может отставать от часов.",
    "Estado {model} ligado al reloj, evaluado en la época indicada del vector, que puede ir por detrás del reloj."
  ],
  "Cached scientific vector. Only the marker is translated with its clock-driven parent using the cached parent-relative offset.": [
    "متجه علمي مخزن. تُزاح العلامة وحدها مع الجسم الرئيسي المرتبط بالساعة باستخدام الإزاحة النسبية المخزنة.",
    "科学向量来自缓存。仅标记通过缓存的相对母体偏移量，随时钟驱动的母体一起平移。",
    "Vecteur scientifique en cache. Seul le repère est déplacé avec son corps parent piloté par l’horloge, selon le décalage relatif en cache.",
    "Научный вектор из кэша. Только маркер смещается с родительским телом, связанным с часами, используя сохранённое относительное смещение.",
    "Vector científico en caché. Solo el marcador se desplaza con su cuerpo principal ligado al reloj usando el desplazamiento relativo almacenado."
  ],
  "Cached snapshot fixed at its listed scientific-vector epoch.": [
    "لقطة مخزنة ثابتة عند حقبة متجهها العلمي المبينة.",
    "缓存快照固定在所列科学向量历元。",
    "Instantané en cache fixé à l’époque indiquée de son vecteur scientifique.",
    "Снимок кэша фиксирован на указанную эпоху научного вектора.",
    "Instantánea en caché fijada en la época indicada de su vector científico."
  ],
  "Local high-precision JPL Development Ephemeris state evaluated at TDB; Earth and Moon are separate center states.": [
    "حالة محلية عالية الدقة من JPL Development Ephemeris محسوبة وفق TDB؛ للأرض والقمر حالتان منفصلتان لمركزيهما.",
    "本地高精度 JPL Development Ephemeris 状态按 TDB 计算；地球和月球分别使用各自中心的状态。",
    "État local de haute précision JPL Development Ephemeris évalué en TDB ; la Terre et la Lune ont des états de centre distincts.",
    "Локальное высокоточное состояние JPL Development Ephemeris рассчитано в TDB; центры Земли и Луны представлены отдельно.",
    "Estado local de alta precisión de JPL Development Ephemeris evaluado en TDB; la Tierra y la Luna tienen estados de centro separados."
  ],
  "DE440s contains planetary-system barycenter segments, rather than center-of-body segments, for Mars, Jupiter, Saturn, Uranus, and Neptune; those five display states are identified as system barycenters.": [
    "يحتوي DE440s على مقاطع لمراكز كتلة الأنظمة الكوكبية، لا لمراكز الأجرام، لكل من المريخ والمشتري وزحل وأورانوس ونبتون؛ وتُعرّف هذه الحالات الخمس المعروضة بأنها مراكز كتلة أنظمة.",
    "DE440s 为火星、木星、土星、天王星和海王星提供行星系统质心段，而非天体中心段；这五个显示状态均标为系统质心。",
    "DE440s contient des segments de barycentres de systèmes, et non de centres des corps, pour Mars, Jupiter, Saturne, Uranus et Neptune ; ces cinq états affichés sont identifiés comme tels.",
    "Для Марса, Юпитера, Сатурна, Урана и Нептуна DE440s содержит сегменты барицентров планетных систем, а не центров тел; эти пять состояний так и обозначены.",
    "DE440s contiene segmentos de baricentros de sistemas planetarios, no de centros de cuerpos, para Marte, Júpiter, Saturno, Urano y Neptuno; esos cinco estados se identifican como baricentros de sistemas."
  ],
  "States are simultaneous geometric heliocentric vectors; no observer light-time, aberration, or topocentric correction is applied.": [
    "الحالات متجهات هندسية شمسية المركز ومتزامنة؛ لا تُطبق تصحيحات زمن انتقال الضوء للمراقب أو الزيغ أو تصحيح موضع الراصد على السطح.",
    "状态为同时刻的几何日心向量；未施加观测者光行时、光行差或站心修正。",
    "Les états sont des vecteurs héliocentriques géométriques simultanés ; aucune correction de temps de lumière, d’aberration ou topocentrique n’est appliquée.",
    "Состояния — одновременные геометрические гелиоцентрические векторы; поправки на время распространения света, аберрацию и топоцентр не применяются.",
    "Los estados son vectores heliocéntricos geométricos simultáneos; no se aplican correcciones de tiempo de luz del observador, aberración ni topocéntricas."
  ],
  "UTC conversion uses Skyfield's bundled leap-second table. Future UTC dates cannot include leap seconds that have not yet been announced.": [
    "يستخدم تحويل UTC جدول الثواني الكبيسة المرفق مع Skyfield. لا يمكن للتواريخ المستقبلية احتساب ثوانٍ كبيسة لم يُعلن عنها بعد.",
    "UTC 转换使用 Skyfield 随附的闰秒表。未来 UTC 日期无法计入尚未公布的闰秒。",
    "La conversion UTC utilise la table de secondes intercalaires fournie avec Skyfield. Les dates UTC futures ne peuvent inclure des secondes intercalaires non encore annoncées.",
    "Преобразование UTC использует встроенную таблицу дополнительных секунд Skyfield. Будущие даты UTC не могут учитывать ещё не объявленные дополнительные секунды.",
    "La conversión UTC usa la tabla de segundos intercalares incluida en Skyfield. Las fechas UTC futuras no pueden incorporar segundos intercalares aún no anunciados."
  ],
  "The local DE440s kernel covers TDB JD 2396752.5 through 2506352.5 (approximately 1849-12-26 through 2150-01-21 UTC).": [
    "يغطي ملف DE440s المحلي المجال TDB JD 2396752.5 إلى 2506352.5 (تقريباً من 1849-12-26 إلى 2150-01-21 UTC).",
    "本地 DE440s 内核覆盖 TDB JD 2396752.5 至 2506352.5（约为 UTC 1849-12-26 至 2150-01-21）。",
    "Le noyau DE440s local couvre TDB JD 2396752.5 à 2506352.5 (environ du 1849-12-26 au 2150-01-21 UTC).",
    "Локальное ядро DE440s охватывает TDB JD от 2396752.5 до 2506352.5 (примерно с 1849-12-26 по 2150-01-21 UTC).",
    "El núcleo local DE440s cubre TDB JD 2396752.5 a 2506352.5 (aproximadamente del 1849-12-26 al 2150-01-21 UTC)."
  ],
  "The viewer-facing 'earth' state is a compatibility alias for the JPL Table 1 Earth-Moon-barycenter solution, not Earth's geocenter.": [
    "الحالة 'earth' في العارض اسم بديل للتوافق مع حل مركز كتلة الأرض والقمر في جدول JPL رقم 1، وليست مركز الأرض.",
    "界面中的 'earth' 状态是 JPL 表 1 地月质心解的兼容别名，并非地球地心。",
    "L’état 'earth' de l’interface est un alias de compatibilité pour la solution du barycentre Terre-Lune de la table 1 JPL, pas le géocentre terrestre.",
    "Состояние 'earth' в интерфейсе — псевдоним совместимости для решения барицентра Земли и Луны из таблицы 1 JPL, а не геоцентр Земли.",
    "El estado 'earth' del visor es un alias de compatibilidad para la solución del baricentro Tierra-Luna de la tabla 1 de JPL, no el geocentro terrestre."
  ],
  "JPL's Table 1 approximation is intended for 1800-2050 and is less precise than Horizons or a Development Ephemeris.": [
    "تقريب جدول JPL رقم 1 مخصص للفترة 1800-2050، وهو أقل دقة من Horizons أو Development Ephemeris.",
    "JPL 表 1 近似模型适用于 1800-2050，精度低于 Horizons 或 Development Ephemeris。",
    "L’approximation de la table 1 JPL est prévue pour 1800-2050 et est moins précise que Horizons ou une Development Ephemeris.",
    "Приближение таблицы 1 JPL предназначено для 1800-2050 и менее точно, чем Horizons или Development Ephemeris.",
    "La aproximación de la tabla 1 de JPL está prevista para 1800-2050 y es menos precisa que Horizons o una Development Ephemeris."
  ],
  "The model evaluates its formula with JD(UTC), not JDTDB; no high-precision time-scale conversion is performed.": [
    "يحسب النموذج صيغته باستخدام JD(UTC)، لا JDTDB؛ ولا يُجرى تحويل عالي الدقة للمقياس الزمني.",
    "模型使用 JD(UTC) 而非 JDTDB 计算公式；未进行高精度时间尺度转换。",
    "Le modèle évalue sa formule avec JD(UTC), pas JDTDB ; aucune conversion temporelle de haute précision n’est effectuée.",
    "Модель вычисляет формулу с JD(UTC), а не JDTDB; высокоточное преобразование шкал времени не выполняется.",
    "El modelo evalúa su fórmula con JD(UTC), no JDTDB; no realiza una conversión de escala temporal de alta precisión."
  ],
  "This adapter does not claim velocity vectors because the source table supplies orbital elements rather than state-vector velocities.": [
    "لا يقدم هذا المهايئ متجهات سرعة، لأن الجدول المصدر يوفر عناصر مدارية لا سرعات متجهات الحالة.",
    "此适配器不提供速度向量，因为源表给出轨道根数而非状态向量速度。",
    "Cet adaptateur ne fournit pas de vecteurs vitesse : la table source donne des éléments orbitaux, pas des vitesses de vecteurs d’état.",
    "Адаптер не заявляет векторы скорости, поскольку исходная таблица содержит орбитальные элементы, а не скорости векторов состояния.",
    "Este adaptador no proporciona vectores de velocidad porque la tabla fuente contiene elementos orbitales, no velocidades de vectores de estado."
  ],
  "Moon, natural satellites, small bodies, spacecraft, and stellar objects remain cached snapshots at their own stated epochs.": [
    "يبقى القمر والأقمار الطبيعية والأجرام الصغيرة والمركبات الفضائية والأجرام النجمية لقطات مخزنة عند حقبها المعلنة.",
    "月球、天然卫星、小天体、航天器和恒星对象仍使用各自注明历元的缓存快照。",
    "La Lune, les satellites naturels, petits corps, engins spatiaux et objets stellaires restent des instantanés en cache à leurs époques indiquées.",
    "Луна, естественные спутники, малые тела, космические аппараты и звёздные объекты остаются снимками кэша на собственные указанные эпохи.",
    "La Luna, los satélites naturales, cuerpos menores, naves y objetos estelares siguen siendo instantáneas en caché en sus épocas indicadas."
  ],
  "Deterministic offline state derived from JPL Table 1 mean orbital elements; lower precision than Horizons or a Development Ephemeris.": [
    "حالة حتمية دون اتصال مشتقة من متوسط العناصر المدارية في جدول JPL رقم 1؛ بدقة أقل من Horizons أو Development Ephemeris.",
    "由 JPL 表 1 平均轨道根数导出的确定性离线状态；精度低于 Horizons 或 Development Ephemeris。",
    "État déterministe hors ligne dérivé des éléments orbitaux moyens de la table 1 JPL ; moins précis que Horizons ou une Development Ephemeris.",
    "Детерминированное автономное состояние по средним орбитальным элементам таблицы 1 JPL; точность ниже, чем у Horizons или Development Ephemeris.",
    "Estado determinista sin conexión derivado de los elementos orbitales medios de la tabla 1 de JPL; menor precisión que Horizons o una Development Ephemeris."
  ],
  "Not an independent Earth-orbit record; this SGP4 provider does not apply.": [
    "هذا ليس سجلاً لمدار أرضي مستقل؛ لا ينطبق عليه مزوّد SGP4 هذا.",
    "这不是独立的地球轨道记录；此 SGP4 提供程序不适用。",
    "Ce n’est pas une fiche d’orbite terrestre indépendante ; ce fournisseur SGP4 ne s’applique pas.",
    "Это не запись независимой околоземной орбиты; этот источник SGP4 неприменим.",
    "No es un registro independiente de órbita terrestre; este proveedor SGP4 no se aplica."
  ],
  "Catalog marks this object as decayed; no present-day point will be invented.": [
    "يشير الفهرس إلى عودة هذا الجسم إلى الغلاف الجوي؛ لن تُختلق نقطة لموقعه الحالي.",
    "目录标记此物体已陨落；不会编造当前的位置点。",
    "Le catalogue signale la rentrée atmosphérique de cet objet ; aucun point actuel ne sera inventé.",
    "Каталог отмечает сход объекта с орбиты; современное положение не будет выдумано.",
    "El catálogo marca este objeto como reentrado; no se inventará un punto actual."
  ],
  "SATCAT reports {code}: public elements unavailable. No trajectory is inferred.": [
    "يفيد SATCAT بالرمز {code}: العناصر العامة غير متاحة. لا يُستنتج أي مسار.",
    "SATCAT 报告 {code}：公开根数不可用。不会推断轨迹。",
    "SATCAT indique {code} : éléments publics indisponibles. Aucune trajectoire n’est déduite.",
    "SATCAT сообщает {code}: открытые элементы недоступны. Траектория не восстанавливается.",
    "SATCAT informa {code}: elementos públicos no disponibles. No se infiere ninguna trayectoria."
  ],
  "Public propagated estimate; numerical digits are not measured accuracy. Covariance unavailable.": [
    "تقدير محسوب من بيانات عامة؛ لا تمثل الأرقام دقة مقاسة. التغاير غير متاح.",
    "基于公开数据的轨道推算；数字位数不代表实测精度。协方差不可用。",
    "Estimation propagée publique ; les chiffres ne sont pas une précision mesurée. Covariance indisponible.",
    "Расчётная оценка по открытым данным; число знаков не означает измеренную точность. Ковариация недоступна.",
    "Estimación propagada con datos públicos; los dígitos no representan precisión medida. Covarianza no disponible."
  ],
  "Source returned no public orbital elements.": [
    "لم يُرجع المصدر أي عناصر مدارية عامة.",
    "来源未返回公开轨道根数。",
    "La source n’a renvoyé aucun élément orbital public.",
    "Источник не вернул открытых орбитальных элементов.",
    "La fuente no devolvió elementos orbitales públicos."
  ],
  "Orbital elements have not been cached. Load public orbit to inspect this object.": [
    "لم تُخزن العناصر المدارية بعد. حمّل المدار العام لفحص هذا الجسم.",
    "轨道根数尚未缓存。请加载公开轨道以检查此物体。",
    "Les éléments orbitaux ne sont pas en cache. Chargez l’orbite publique pour inspecter cet objet.",
    "Орбитальные элементы не закэшированы. Загрузите открытую орбиту для просмотра объекта.",
    "Los elementos orbitales no están en caché. Cargue la órbita pública para inspeccionar este objeto."
  ],
  "Requested UTC is more than seven days from the element epoch; refresh or inspect near that epoch.": [
    "وقت UTC المطلوب يبعد أكثر من سبعة أيام عن حقبة العناصر؛ حدّث البيانات أو افحص وقتاً قريباً من تلك الحقبة.",
    "请求的 UTC 距根数历元超过七天；请刷新数据或查看接近该历元的时刻。",
    "L’UTC demandé est à plus de sept jours de l’époque des éléments ; actualisez ou inspectez près de cette époque.",
    "Запрошенное UTC отстоит от эпохи элементов более чем на семь дней; обновите данные или выберите время ближе к эпохе.",
    "La UTC solicitada está a más de siete días de la época de los elementos; actualice o inspeccione cerca de esa época."
  ],
  "More than one day from the element epoch; errors may be substantial and are not quantified.": [
    "أكثر من يوم واحد من حقبة العناصر؛ قد تكون الأخطاء كبيرة ولم تُقدّر كمياً.",
    "距根数历元超过一天；误差可能很大，且未量化。",
    "À plus d’un jour de l’époque des éléments ; les erreurs peuvent être importantes et ne sont pas quantifiées.",
    "Более суток от эпохи элементов; ошибки могут быть значительными и не оценены количественно.",
    "A más de un día de la época de los elementos; los errores pueden ser importantes y no están cuantificados."
  ],
  "Using an older local cache; upstream data may have changed.": [
    "تُستخدم ذاكرة مؤقتة محلية أقدم؛ ربما تغيرت بيانات المصدر.",
    "正在使用较旧的本地缓存；上游数据可能已变化。",
    "Utilisation d’un cache local plus ancien ; les données sources ont pu changer.",
    "Используется старый локальный кэш; данные источника могли измениться.",
    "Se usa una caché local antigua; los datos de la fuente pueden haber cambiado."
  ],
  "Trajectory sampling failed; no partial path is joined across invalid samples.": [
    "فشل أخذ عينات المسار؛ لا تُوصل المقاطع الجزئية عبر عينات غير صالحة.",
    "轨迹采样失败；不会跨越无效样本连接局部路径。",
    "Échec de l’échantillonnage ; aucun tracé partiel ne relie des échantillons invalides.",
    "Сбой выборки траектории; частичные пути не соединяются через некорректные точки.",
    "Falló el muestreo; no se unen rutas parciales a través de muestras inválidas."
  ],
  "Local propagation unavailable: {detail}": [
    "حساب المدار محلياً غير متاح: {detail}",
    "本地轨道推算不可用：{detail}",
    "Propagation locale indisponible : {detail}",
    "Локальный расчёт орбиты недоступен: {detail}",
    "Propagación local no disponible: {detail}"
  ],
  "Orbital-source refresh failed; last good cache retained: {detail}": [
    "فشل تحديث المصدر المداري؛ احتُفظ بآخر ذاكرة مؤقتة صالحة: {detail}",
    "轨道来源刷新失败；保留最后有效缓存：{detail}",
    "Échec d’actualisation de la source orbitale ; dernier cache valide conservé : {detail}",
    "Не удалось обновить источник орбиты; сохранён последний корректный кэш: {detail}",
    "Falló la actualización de la fuente orbital; se conserva la última caché válida: {detail}"
  ],
  "Orbital cache checked. Requests are limited to once per object per two hours.": [
    "فُحصت الذاكرة المؤقتة المدارية. تقتصر الطلبات على مرة لكل جسم كل ساعتين.",
    "已检查轨道缓存。每个物体每两小时最多请求一次。",
    "Cache orbital vérifié. Les requêtes sont limitées à une par objet toutes les deux heures.",
    "Орбитальный кэш проверен. Запросы ограничены одним на объект каждые два часа.",
    "Caché orbital comprobada. Las solicitudes se limitan a una por objeto cada dos horas."
  ],
  "Object is not present in the local public catalog.": [
    "الجسم غير موجود في الفهرس العام المحلي.",
    "物体不在本地公共目录中。",
    "L’objet est absent du catalogue public local.",
    "Объекта нет в локальном открытом каталоге.",
    "El objeto no está en el catálogo público local."
  ],
  "Please wait two seconds between orbital-source requests.": [
    "يرجى الانتظار ثانيتين بين طلبات المصدر المداري.",
    "轨道来源请求之间请等待两秒。",
    "Veuillez attendre deux secondes entre les requêtes à la source orbitale.",
    "Подождите две секунды между запросами к источнику орбит.",
    "Espere dos segundos entre solicitudes a la fuente orbital."
  ],
  "Local DE440s kernel not found. The host must install the documented kernel.": [
    "لم يُعثر على ملف DE440s المحلي. يجب على المضيف تثبيت الملف الموثق.",
    "未找到本地 DE440s 内核。主机需按文档安装内核。",
    "Noyau DE440s local introuvable. L’hôte doit installer le noyau documenté.",
    "Локальное ядро DE440s не найдено. Владельцу сервера нужно установить ядро по документации.",
    "No se encontró el núcleo local DE440s. El administrador debe instalar el núcleo documentado."
  ],
  "Local DE440s kernel could not be opened ({error}); the host should verify the kernel.": [
    "تعذّر فتح ملف DE440s المحلي ({error})؛ ينبغي للمضيف التحقق من الملف.",
    "无法打开本地 DE440s 内核（{error}）；主机应核查内核。",
    "Impossible d’ouvrir le noyau DE440s local ({error}) ; l’hôte doit le vérifier.",
    "Не удалось открыть локальное ядро DE440s ({error}); владельцу следует проверить ядро.",
    "No se pudo abrir el núcleo local DE440s ({error}); el administrador debe verificarlo."
  ],
  "DE440s could not evaluate the requested state ({error}).": [
    "تعذّر على DE440s حساب الحالة المطلوبة ({error}).",
    "DE440s 无法计算请求的状态（{error}）。",
    "DE440s n’a pas pu évaluer l’état demandé ({error}).",
    "DE440s не смог рассчитать запрошенное состояние ({error}).",
    "DE440s no pudo evaluar el estado solicitado ({error})."
  ],
  "High-precision local ephemeris was unavailable; the approximate provider was used instead. Reason: {reason}": [
    "لم تتوفر البيانات الفلكية المحلية عالية الدقة؛ استُخدم المزوّد التقريبي بدلاً منها. السبب: {reason}",
    "本地高精度星历不可用；已改用近似提供程序。原因：{reason}",
    "Les éphémérides locales de haute précision étaient indisponibles ; le fournisseur approximatif a été utilisé. Motif : {reason}",
    "Локальные высокоточные эфемериды недоступны; использован приближённый источник. Причина: {reason}",
    "Las efemérides locales de alta precisión no estaban disponibles; se usó el proveedor aproximado. Motivo: {reason}"
  ],
  "Unavailable. Display sphere only; no DEM or measured lunar orientation.": [
    "غير متاح. كرة للعرض فقط؛ لا يوجد نموذج ارتفاع رقمي أو اتجاه قمري مقاس.",
    "不可用。仅为显示球体；未使用 DEM 或实测月球朝向。",
    "Indisponible. Sphère d’affichage uniquement ; ni MNT ni orientation lunaire mesurée.",
    "Недоступно. Только сфера для отображения; нет ЦМР или измеренной ориентации Луны.",
    "No disponible. Solo una esfera visual; sin modelo digital de elevación ni orientación lunar medida."
  ],
  "No marker or path is drawn for an unavailable position.": [
    "لا تُرسم علامة أو مسار عندما يكون الموقع غير متاح.",
    "位置不可用时不绘制标记或路径。",
    "Aucun repère ni tracé n’est dessiné pour une position indisponible.",
    "Для недоступного положения маркер и путь не рисуются.",
    "No se dibuja ningún marcador ni ruta si la posición no está disponible."
  ],
  "Unavailable / not supplied": [
    "غير متاح / لم يُقدّم",
    "不可用／未提供",
    "Indisponible / non fourni",
    "Недоступно / не предоставлено",
    "No disponible / no suministrado"
  ],
  "None recorded": [
    "لم يُسجّل شيء",
    "无记录",
    "Aucun enregistrement",
    "Не записано",
    "Ninguno registrado"
  ],
  "Not applicable; catalog center: {center}": [
    "لا ينطبق؛ مركز الفهرس: {center}",
    "不适用；目录中心：{center}",
    "Sans objet ; centre du catalogue : {center}",
    "Неприменимо; центр каталога: {center}",
    "No se aplica; centro del catálogo: {center}"
  ],
  "Sun-centered geometric state vectors requested from JPL Horizons with EPHEM_TYPE=VECTORS, CENTER=500@10, REF_PLANE=ECLIPTIC, REF_SYSTEM=ICRF, OUT_UNITS=KM-S, and VEC_TABLE=2.": [
    "متجهات حالة هندسية شمسية المركز مطلوبة من JPL Horizons باستخدام EPHEM_TYPE=VECTORS وCENTER=500@10 وREF_PLANE=ECLIPTIC وREF_SYSTEM=ICRF وOUT_UNITS=KM-S وVEC_TABLE=2.",
    "从 JPL Horizons 请求的几何日心状态向量，使用 EPHEM_TYPE=VECTORS、CENTER=500@10、REF_PLANE=ECLIPTIC、REF_SYSTEM=ICRF、OUT_UNITS=KM-S 和 VEC_TABLE=2。",
    "Vecteurs d’état géométriques héliocentriques demandés à JPL Horizons avec EPHEM_TYPE=VECTORS, CENTER=500@10, REF_PLANE=ECLIPTIC, REF_SYSTEM=ICRF, OUT_UNITS=KM-S et VEC_TABLE=2.",
    "Геометрические гелиоцентрические векторы состояния запрошены у JPL Horizons с EPHEM_TYPE=VECTORS, CENTER=500@10, REF_PLANE=ECLIPTIC, REF_SYSTEM=ICRF, OUT_UNITS=KM-S и VEC_TABLE=2.",
    "Vectores de estado heliocéntricos geométricos solicitados a JPL Horizons con EPHEM_TYPE=VECTORS, CENTER=500@10, REF_PLANE=ECLIPTIC, REF_SYSTEM=ICRF, OUT_UNITS=KM-S y VEC_TABLE=2."
  ],
  "Artificial satellite positions and orbit tracks are Earth-centered TEME coordinates propagated from public CelesTrak GP/TLE data with SGP4. Ownership comes from the matching CelesTrak SATCAT OWNER field. The default sample is balanced across stations, visual, weather, GPS operations, geosynchronous, and science groups. This layer is lower precision than JPL planetary ephemerides and is displayed as an approximate overlay.": [
    "مواقع الأقمار الاصطناعية ومساراتها إحداثيات TEME متمركزة حول الأرض محسوبة من بيانات CelesTrak GP/TLE العامة باستخدام SGP4. تأتي الملكية من حقل OWNER المطابق في CelesTrak SATCAT. العينة الافتراضية موزعة بين مجموعات المحطات والرصد البصري والطقس وGPS والأقمار المتزامنة مع الأرض والعلوم. هذه الطبقة أقل دقة من بيانات JPL الكوكبية وتُعرض كتراكب تقريبي.",
    "人造卫星位置及轨道路径使用地心 TEME 坐标，由公开 CelesTrak GP/TLE 数据通过 SGP4 推算。归属来自对应的 CelesTrak SATCAT OWNER 字段。默认样本均衡选自空间站、目视观测、气象、GPS 运行、地球同步和科学组。此图层精度低于 JPL 行星星历，以近似叠加层显示。",
    "Les positions et trajectoires des satellites artificiels sont en coordonnées TEME géocentriques, propagées avec SGP4 à partir des données publiques CelesTrak GP/TLE. L’appartenance provient du champ OWNER correspondant de CelesTrak SATCAT. L’échantillon par défaut est équilibré entre les groupes stations, visuels, météo, GPS opérationnels, géosynchrones et scientifiques. Cette couche est moins précise que les éphémérides planétaires JPL et s’affiche en superposition approximative.",
    "Положения и траектории искусственных спутников заданы в геоцентрических координатах TEME, рассчитанных SGP4 по открытым данным CelesTrak GP/TLE. Принадлежность берётся из соответствующего поля OWNER в CelesTrak SATCAT. Выборка сбалансирована по группам станций, визуального наблюдения, погоды, действующих GPS, геосинхронных и научных спутников. Точность этого слоя ниже планетных эфемерид JPL; он показан как приближённое наложение.",
    "Las posiciones y trayectorias de satélites artificiales son coordenadas TEME geocéntricas propagadas con SGP4 a partir de datos públicos CelesTrak GP/TLE. La propiedad procede del campo OWNER correspondiente de CelesTrak SATCAT. La muestra predeterminada está equilibrada entre estaciones, observación visual, meteorología, GPS operativos, geosíncronos y ciencia. Esta capa tiene menor precisión que las efemérides planetarias JPL y se muestra como una superposición aproximada."
  ],
  "Altitude subtracts the SGP4 WGS-72 equatorial radius and is only an approximate display value. The orbit track is an Earth-centered TEME SGP4 propagation, not a JPL planetary ephemeris.": [
    "يُحسب الارتفاع بطرح نصف القطر الاستوائي WGS-72 المستخدم في SGP4، وهو قيمة تقريبية للعرض فقط. المسار ناتج عن حساب SGP4 في إطار TEME متمركز حول الأرض، وليس بيانات فلكية كوكبية من JPL.",
    "高度通过减去 SGP4 的 WGS-72 赤道半径得到，仅为近似显示值。轨道路径是地心 TEME 下的 SGP4 推算，并非 JPL 行星星历。",
    "L’altitude soustrait le rayon équatorial WGS-72 de SGP4 et n’est qu’une valeur approximative d’affichage. La trajectoire est une propagation SGP4 en TEME géocentrique, pas une éphéméride planétaire JPL.",
    "Высота получается вычитанием экваториального радиуса WGS-72 для SGP4 и служит лишь приближённым значением для отображения. Траектория — расчёт SGP4 в геоцентрической TEME, а не планетная эфемерида JPL.",
    "La altitud resta el radio ecuatorial WGS-72 de SGP4 y es solo un valor visual aproximado. La trayectoria es una propagación SGP4 en TEME geocéntrico, no una efeméride planetaria JPL."
  ]
};
