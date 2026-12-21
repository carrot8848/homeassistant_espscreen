"""A text as a screen can draw it (docs/ICONS.md, "An icon in a text"; docs/RESPONSIVE.md, "Fonts").

The screens' text fonts carry `GLYPHS` and nothing else, and LVGL draws a box for a character a font lacks. So a text
that is only shown (a tile's name, an event's title, a track's title and artist, a room) goes through `words`:

- a character of the set stays;
- a known emoji becomes the Material Design icon that stands for it (`EMOJI`), as that icon's own character, when the
  screen being written for draws icons in a text (the word `text_icons` in its Screen features, firmware 0.70.0:
  components/smart_display/text_icons.h hangs an icon font behind each text font) and carries that icon
  (tile_icons.carried: the fixed set, or one of the screen's own);
- a letter with an accent the fonts lack folds to what they have;
- anything else is left out, with the space it leaves doubled or at an end.

A firmware that does not say the word gets the same text without the icons, so nothing changes for it but the box.
What goes back to Home Assistant as it was sent (a select's option, a light's effect, a player's source) is not such a
text: the screen sends those words back, so they go through core.short, which only cuts.

Nothing here knows a screen: the manager sets what the screen being served draws around what it sends to it
(`drawing(icons, in_text)`), as tile_icons.carrying did before it.
"""
import contextvars
import unicodedata

import i18n
import tile_icons

# The characters the screens' text fonts carry (the five glyph lists of packages/core.yaml; tests/test_header_bar.py
# keeps them equal): every letter European languages write with since app 0.2.90, and every printable ASCII character
# and three hearts since firmware 0.36.0.
GLYPHS = frozenset('<>—&@!,.?"%()+-_:°0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ abcdefghijklmnopqrstuvwxyz/…·•\'#*=;²³µ–$^~|`[]{}\\×©®™¢¥§♡♥❤ÀÁÂÃÄÅÆÇÈÉÊËÌÍÎÏÐÑÒÓÔÕÖØÙÚÛÜÝÞßàáâãäåæçèéêëìíîïðñòóôõöøùúûüýþÿŃńĚěŇňĂăĐđĀāĒēĪīŪūŒœ„“”‘’«»‹›¿¡€£')
# The letters of firmware from before the languages (0.2.75 and older), which gets what it can draw.
# The accents of Latin Extended-A, which the Chinese cut (Noto Sans SC) has no glyphs for: a screen built in Chinese
# leaves them out (docs/TRANSLATING.md), every other screen draws them in Roboto.
LATIN_EXTENDED = frozenset('ĄąĆćĊċČčĎďĖėĘęĞğĠġĢģĦħĮįİıĶķĹĺĻļĽľĿŀŁłŅņŐőŔŕŘřŚśŞşŠšŤťŮůŰűŲųŴŵŶŷŸŹźŻżŽžȘșȚț')
LEGACY_GLYPHS = frozenset("<>—&@!,.?\"%()+-_:°0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ abcdefghijklmnopqrstuvwxyzäöüÄÖÜß/…·'#*=;²³µéèëêïîóôàáâçñúû–")
# The letters of a language written in another script, which a screen built in that language carries beside GLYPHS
# (packages/core.yaml's SCRIPT_GLYPHS_<SCRIPT>, a test keeps the two equal; docs/TRANSLATING.md, "Letters"): its
# translation file's `_meta.script` names the list.
SCRIPT_GLYPHS = {'cyrillic': frozenset('АБВГДЕЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯабвгдежзийклмнопрстуфхцчшщъыьэюяЁё№'),
                 'han': frozenset('、。《》【】！（），：；？～￥一丁七万丈三上下不与丑专且世丘丙业丛东丝丢两严丧个中丰串临丸丹为主丽举乃久么义之乌乎乏乐乒乓乔乖乘乙九乞也习乡书买乱乳了予争事二于亏云互五井亚些亡交亦产亩享京亭亮亲人亿什仁仅仆仇今介仍从仓仔他仗付仙代令以仪们仰件价任份仿企伍伏伐休众优伙会伞伟传伤伪伯估伴伶伸似但位低住体何余佛作你佣佩佳使侄例侍供依侦侧侨侮侵便促俄俊俗俘保信俩俭修俯俱倍倒倘候倚借倡倦债值倾假偏做停健偶偷偿傅傍储催傲傻像僚僵僻儿允元兄充兆先光克免兔党入全八公六兰共关兴兵其具典养兼兽内冈册再冒写军农冠冤冬冰冲决况冶冷冻净准凉减凑凝几凡凤凭凯凳凶出击刀刃分切刊刑划列刘则刚创初删判利别刮到制刷券刺刻剂剃削前剑剖剥剧剩剪副割劈力劝办功加务劣动助努劫励劲劳势勇勉勒勤勺勾勿匀包匆化北匙匠匪匹区医十千升午半华协单卖南博卜占卡卧卫印危即却卵卷卸厂厅历厉压厌厕厘厚原厦厨去县参又叉及友双反发叔取受变叙叛叠口古句另叨只叫召叮可台史右叶号司叹叼吃各合吉吊同名后吐向吓吗君吞否吧吨吩含听启吴吵吸吹吼呀呆呈告员呜呢周味呼命和咏咐咬咱咳咸咽哀品哄哈响哑哗哥哨哪哭哲唇唉唐唤售唯唱啄商啊啦喂善喇喉喊喘喜喝喷嗓嗽嘉嘱嘴器嚷嚼囊四回因团园困围固国图圆圈土圣在地场圾址均坊坏坐坑块坚坛坝坟坡坦垂垃垄型垒垦垫垮埋城域培基堂堆堡堤堪堵塌塑塔塘塞填境墓墙增墨壁壤士壮声壳壶处备复夏夕外多夜够大天太夫央失头夸夹夺奇奉奋奏奔奖套奥女奴奶奸她好如妄妇妈妖妙妥妨妹妻始姐姑姓委姜姥姨姻姿威娃娇娘娱婆婚婶媒嫁嫂嫌嫩子孔孕字存孙孝孟季孤学孩宁它宅宇守安宋完宏宗官宙定宜宝实审客宣室宪宫宰害宴宵家容宽宾宿寄密寇富寒察寨寸对寺寻导寿封射将尊小少尔尖尘尚尝尤就尸尺尼尽尾尿局层居屈届屋屏屑展属屠屡屯山屿岁岂岔岗岛岩岭岸峡峰崇崖崭嵌川州巡工左巧巨巩差己已巴巷巾币市布帅帆师希帐帖帘帜帝带席帮常帽幅幕干平年并幸幻幼广庄庆床序库应底店庙府废度座庭康庸廉廊延建开异弃弄弊式弓引弟张弦弯弱弹强归当录形彩影役彻彼往征径待很律徐徒得御循微德心必忆忌忍志忘忙忠忧快念忽怀态怎怒怕怖怜思怠急性怨怪总恋恐恒恢恨恩恭息恰恳恶恼悄悉悔悟悠患悦您悬悲悼情惊惑惕惜惠惧惨惩惭惯惰想惹愁愈愉意愚感愤愧愿慈慌慎慕慢慧慨慰懂懒戏成我戒或战戚截戴户房所扁扇手才扎扑扒打扔托扛扣执扩扫扬扭扮扯扰扶批找承技抄把抑抓投抖抗折抚抛抢护报披抬抱抵抹押抽担拆拉拌拍拐拒拔拖拘招拜拟拢拣拥拦拨择括拳拴拼拾拿持挂指按挎挑挖挠挡挣挤挥挨挪振挺挽捆捉捎捏捐捕捞损捡换捧据捷掀授掉掌掏排掘掠探接控推掩揉描提插握揪揭援搁搂搅搏搜搞搬搭携摄摆摇摊摔摘摧摩摸撇撑撒撕撞撤播操擦攀支收改攻放政故效敌敏救教敞敢散敬数敲整文斑斗料斜斤斥斧斩断斯新方施旁旅旋族旗无既日旦旧旨早旬旱时旷旺昂昆昌明昏易昙星映春昨是昼显晃晋晌晒晓晕晚晨普景晴晶智暂暑暖暗暮暴曰曲更曾替最月有朋服朗望朝期木未末本术朱朴朵机朽杀杂权杆李杏材村杜束杠条来杨杯杰松板极构析枕林果枝枣枪枯架柄柏某染柔柜查柱柳柴柿标栋栏树栗校株样核根格栽桂桃框案桌桐桑档桥桨桶梁梅梢梦梨梯械梳检棉棋棍棒棕棚森棵椅植椒楚楼概榆榜榨榴槐槽模横樱橘橡欠次欢欣欧欲欺款歇歉歌止正此步武歪死歼殃殊残殖段殿毁毅母每毒比毕毙毛毫毯氏民气氛氧氮水永汁求汇汉汗江池污汤汪汽沃沈沉沙沟没沫河沸油治沾沿泄泉泊法泛泡波泥注泪泰泳泵泻泼泽洁洋洒洗洞津洪洲活洽派流浅浆浇浊测济浑浓浙浩浪浮浴海浸涂消涉涌涓涛涝涤润涨液淋淘淡深混淹添清渐渔渗渠渡渣温港渴游湖湾湿溉源溜溪滋滑滔滚满滤滥滨滩滴漂漆漏演漠漫潜潮澡激灌火灭灯灰灵灶灾灿炉炊炎炒炕炭炮炸点炼烂烈烘烛烟烤烦烧烫热烹焦焰然煌煎煤照煮煲熄熊熔熟燃燕燥爆爪爬爱父爷爸爹爽片版牌牙牛牢牧物牲牵特牺犁犬犯状犹狂狐狗狠狡独狭狮狱狸狼猎猛猜猪猫献猴猾玄率玉王玩环现玻珍珠班球理琴瑞璃瓜瓣瓦瓶甘甚甜生用甩田由甲申电男画畅界畏留畜略番疆疏疑疗疤疫疮疯疲疼疾病症痒痕痛痰瘦登白百皂的皆皇皮皱盆盈益盏盐监盒盖盗盘盛盟目盯盲直相盼盾省眉看真眠眨眯眼着睁睛睡督睬瞎瞒瞧瞬矛知矩短矮石矿码砌砍研砖破础硬确碌碍碎碑碗碧碰磁磨磷示礼社祖祝神祥票祸禁福离禽禾秀私秃秆秋种科秒秘租秤秧秩积称移稀程稍税稠稳稻稼稿穗穴究穷空穿突窃窄窑窗窜窝立竖站竞竟章童竭端竹竿笋笑笔笛符笨第笼等筋筐筑筒答策筛筝筹签简算管箩箭箱篇篮籍米类粉粒粗粘粥粪粮粱精糊糕糖糟糠系紝素索紧紫累絮繁纠红纤约级纪纯纱纲纳纵纷纸纹纺纽线练组细织终绍经绑绒结绕绘给络绝绞统绢绣继绩绪续绳维绵绸绿缎缓编缘缝缠缩缴缸缺罐网罗罚罢罩罪置羊美羞羡群羽翁翅翠翻翼耀老考者而耍耐耕耗耳耻耽聋职联聚聪肃肆肉肌肚肝肠股肢肤肥肩肯育肺肾肿胀胁胃胆背胖胜胞胡胳胶胸能脂脆脉脊脏脑脖脚脱脸脾腊腐腔腥腰腹腾腿膀膊膏膛膜膝膨臂臣自臭至致舅舌舍舒舞舟航般舰舱船艇艘良艰色艳艺节芒芝芦芬芯花芳芹芽苍苏苗若苦英苹茂范茄茅茎茧茫茶荆草荐荒荡荣药荷莫莲获菊菌菜菠萄萌萍萝营落著葛葡董葬葱葵蒙蒜蒸蓄蓝蓬蔑蔬蔽蕉薄薪薯藏虎虏虑虚虫虹虽虾蚀蚁蚂蚊蚕蛇蛋蛙蛛蛮蛾蜂蜓蜘蜜蜡蜻蝇蝴蝶融螺蠢血行衔街衡衣补表衫衬衰袄袋袍袖袜被袭裁裂装裕裙裤裳裹襄西要覆见观规视览觉角解触言誉誓警计订认讨让训议讯记讲许论讽设访证评识诉诊词译试诗诚话诞询该详语误诱说诵请诸读课谁调谅谈谊谋谎谜谢谣谦谨谱谷豆象豪貌贝贞负贡财责贤败货质贩贪贫购贯贱贴贵贷贸费贺贼贿资赌赏赔赖赚赛赞赠赢赤走赴赵赶起趁超越趋趟趣足趴跃跌跑距跟跨跪路跳践踏踢踩踪蹄蹈蹦蹲躁身躬躲躺车轧轨转轮软轰轻载轿较辅辆辈辉辑输辖辛辜辞辟辣辨辩辫辰辱边辽达迁迅过迈迎运近返还这进远违连迟迫述迷迹追退送适逃逆选透逐递途逗通逝速造逢逮逼遇遍道遗遣遥遭遮遵避邀那邦邪邮邻郊郎郑郡部都鄂鄙配酒酬酱酷酸酿醉醋醒采释里重野量金鉴针钉钓钞钟钢钥钩钮钱钳钻钾铁铃铅铜铲银铸铺链销锁锄锅锈锋锐错锛锡锣锤锦键锯锹锻镇镜镰长门闪闭问闯闲间闷闸闹闻阀阁阅阈阔队防阳阴阵阶阻阿附际陆陈降限陕陡院除险陪陵陶陷隆随隐隔隙障隶难雀雁雄雅集雕雨雪零雷雹雾需震霉霜霞露霸霾青静非靠面革鞋鞠鞭音韵页顶顷项顺须顽顾顿颂预领颈频颗题颜额颠颤风飘飞食餐饥饪饭饮饰饱饲饶饺饼饿馅馆馋馒首香马驰驱驳驴驶驻驼驾骂骄骆验骑骗骡骤骨高鬼魂魄魔鱼鲁鲜鸟鸡鸣鸦鸭鸽鹅鹊鹰鹿麦麻黄黎黑默鼓鼠鼻齐齿龄龙龟')}

# Characters that only steer how the one before them is drawn: the variation selectors after an emoji's base ("❤️" is
# U+2764 U+FE0F) and the joiner between emoji. The screens have no glyph for them, so they go (app 0.4.60), from a
# text that only core.short cuts too.
STEERING = dict.fromkeys(map(ord, '︎️‍'))

# The one table of emoji and the icon that stands for each: the emoji people write in a calendar's titles and in
# names, each with an icon of the fixed set (tile_icons.GLYPHS, which every board carries; tests/test_drawn_text.py
# holds every name to it), so a text reads the same on every screen that says `text_icons`. Small and useful, not
# complete: an emoji that is not here is left out of the text. One line an icon, its emoji without their variation
# selectors.
EMOJI = {emoji: icon for icon, every in (
    ('cake-variant', '🎂🍰🧁'), ('party-popper', '🎉🎊🥳'), ('gift', '🎁'), ('star', '⭐🌟★☆'), ('creation', '✨'),
    ('airplane', '✈🛫🛬🛩'), ('car', '🚗🚙🚘🚕'), ('bus', '🚌🚍'), ('train', '🚆🚂🚄🚅🚇🚉'), ('bike', '🚲🚴'),
    ('rocket-launch', '🚀'), ('home', '🏠🏡'), ('briefcase', '💼'), ('laptop', '💻'),
    ('dog', '🐶🐕🐩'), ('cat', '🐱🐈'), ('tree', '🌲🌳🎄'), ('flower', '🌸🌹🌷🌺🌻🌼💐'), ('sprout', '🌱'), ('leaf', '🍃🍂🍁'),
    ('weather-sunny', '☀🌞'), ('weather-partly-cloudy', '⛅🌤'), ('weather-cloudy', '☁'), ('weather-rainy', '🌧☔🌦'),
    ('weather-lightning', '⛈🌩'), ('weather-snowy', '🌨⛄☃'), ('snowflake', '❄'), ('weather-night', '🌙🌛🌜'),
    ('weather-windy', '🌬💨'), ('weather-fog', '🌫'), ('lightning-bolt', '⚡'), ('fire', '🔥'), ('water', '💧💦'),
    ('thermometer', '🌡'), ('phone', '📞☎📱'), ('mailbox', '📬📫📪📭'), ('calendar', '📅📆🗓'), ('clipboard-list', '📋📝'),
    ('folder', '📁📂'), ('package', '📦'), ('bell', '🔔'), ('alarm', '⏰'), ('clock-outline', '🕐🕑🕒🕓🕔🕕🕖🕗🕘🕙🕚🕛'),
    ('timer-outline', '⏱⏲⏳⌛'), ('alert-outline', '⚠'), ('alert-circle', '❗❕‼'), ('check', '✔✓'),
    ('check-circle', '✅☑'), ('close', '❌✖✕'), ('information-outline', 'ℹ'), ('plus', '➕'), ('minus', '➖'),
    ('music-note', '🎵♪'), ('music', '🎶♫'), ('guitar-acoustic', '🎸'), ('piano', '🎹'), ('microphone', '🎤'),
    ('headphones', '🎧'), ('radio', '📻'), ('television', '📺'), ('movie-open', '🎬'), ('gamepad-variant', '🎮'),
    ('palette', '🎨'), ('puzzle-outline', '🧩'), ('silverware-fork-knife', '🍽🍴🍕🍔🍝'), ('coffee-maker', '☕'),
    ('kettle', '🫖'), ('baby-carriage', '👶🍼'), ('account', '👤'), ('account-group', '👥'), ('run', '🏃'),
    ('pool', '🏊'), ('weight', '🏋'), ('bed', '🛏🛌'), ('sofa', '🛋'), ('bathtub', '🛁'), ('shower', '🚿'),
    ('toilet', '🚽'), ('door-closed', '🚪'), ('broom', '🧹'), ('trash-can', '🗑'),
    ('recycle', '♻'), ('lightbulb', '💡'), ('power-plug', '🔌'), ('battery', '🔋'), ('lock', '🔒🔐'),
    ('lock-open', '🔓'), ('shield', '🛡'), ('cog', '⚙'), ('cash', '💰💵💶💷'), ('map-marker', '📍'),
    ('eye', '👁👀'), ('sleep', '💤😴'), ('robot', '🤖'), ('wifi', '📶'),
    ('arrow-right', '→➡'), ('arrow-left', '←⬅'), ('arrow-up', '↑⬆'), ('arrow-down', '↓⬇'), ('refresh-auto', '🔄'),
    ('play', '▶'), ('pause', '⏸'), ('stop', '⏹'), ('volume-high', '🔊'), ('volume-off', '🔇'),
) for emoji in every}
# The hearts the text fonts do not carry are the one they do, which every firmware since 0.36.0 draws.
EMOJI_AS_TEXT = {heart: '❤' for heart in '🧡💛💚💙💜🖤🤍🤎💕💖💗💓💞💘💝❣'}

_FIXED_CODES = frozenset(tile_icons.GLYPHS.values())

# What the screen being served draws, for this task only: whether its firmware draws an icon that stands in a text.
# Elsewhere (the editor's lists, a screen that never said so) it does not, and the text goes without.
_in_text = contextvars.ContextVar('icons_in_text', default=False)


class drawing:
    """`with drawing(icons, in_text):` the screen these are for carries these icons of its own beside the fixed set
    (tile_icons.carrying) and, with `in_text`, draws an icon that stands in a text."""
    def __init__(self, icons, in_text=False):
        self.carrying, self.in_text, self.token = tile_icons.carrying(icons), bool(in_text), None

    def __enter__(self):
        self.carrying.__enter__()
        self.token = _in_text.set(self.in_text)

    def __exit__(self, *_):
        _in_text.reset(self.token)
        self.carrying.__exit__()


def icons_in_text():
    return _in_text.get()


def one_mu(text):
    """The Greek small letter mu (U+03BC), which Home Assistant writes in "μg/m³", as the micro sign (U+00B5) the
    screens have a glyph for. ESPHome's "µs" and most integrations already use the micro sign."""
    return str(text).replace('μ', 'µ')


def glyphs():
    """The characters the text fonts of the screen being written for carry (i18n.SCREEN), else of every screen."""
    if i18n.legacy_screen():
        return LEGACY_GLYPHS
    script = i18n.screen_script()
    letters = GLYPHS if script == 'han' else GLYPHS | LATIN_EXTENDED
    return letters | SCRIPT_GLYPHS.get(script, frozenset())


def as_on_glass(title):
    """A title a person typed, for the editor's preview. It goes to a screen as it was typed, so a letter of a script
    the screen does not carry is a box on the glass; the preview's fonts carry every script (web/wasm/preview_profiles.py)
    and would write it. Such a letter becomes a character no font has, of as many bytes, which is that box again."""
    lacks = frozenset().union(*SCRIPT_GLYPHS.values()) - glyphs()
    return ''.join('\u07ff' if char in lacks else char for char in title)


def carried(char):
    """Whether `char` is an icon's own character that the screen being served draws in a text: one this module wrote
    into the text before, so a text that went through `drawable` twice is the same."""
    if not icons_in_text() or not 0xF0000 <= ord(char) <= 0xFFFFD:
        return False
    code = f'{ord(char):X}'
    return code in _FIXED_CODES or code in tile_icons.own_icons().values()


def icon(emoji):
    """The character of the icon that stands for `emoji` on the screen being served, or '' where it draws none."""
    code = tile_icons.carried(EMOJI.get(emoji)) if icons_in_text() else None
    return chr(int(code, 16)) if code else ''


def drawable(text):
    """`text` with nothing in it the screen being written for cannot draw."""
    text = one_mu(text)
    known = glyphs()
    if all(char in known or char == '\n' for char in text):
        return text
    out, gap = [], False
    for char in unicodedata.normalize('NFC', text):
        if char not in known and char != '\n':
            # An emoji is its icon or goes; a letter folds to what the fonts have ("ắ" is "a", "ﬁ" is "fi", a
            # no-break space is a space); the rest goes.
            if char in EMOJI:
                char = icon(char)
            elif carried(char):
                pass
            elif char in EMOJI_AS_TEXT:
                char = EMOJI_AS_TEXT[char] if EMOJI_AS_TEXT[char] in known else ''
            else:
                folded = ''.join(c for c in unicodedata.normalize('NFKD', char) if not unicodedata.combining(c))
                char = folded if folded and all(c in known for c in folded) else ''
            if not char:
                gap = True
                continue
        # The space a character that went leaves doubled, or at the start.
        if gap and char == ' ' and (not out or out[-1] == ' '):
            continue
        gap = gap and char == ' '
        out.append(char)
    return ''.join(out).rstrip(' ') if gap else ''.join(out)


def cut(text, limit):
    """`text` in at most `limit` bytes of UTF-8 without breaking a character: an icon is four bytes, as most emoji."""
    return text.encode('utf-8')[:limit].decode('utf-8', errors='ignore')


def short(value, limit):
    """A word that goes back to Home Assistant as it was sent (an option, an effect, a source), cut to `limit` bytes."""
    return cut(one_mu(value).translate(STEERING), limit)


def words(value, limit):
    """A text that is only shown, as the screen being written for can draw it, cut to `limit` bytes."""
    return cut(drawable(value), limit)
