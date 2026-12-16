"""The text rules of namoh_text.py on real definitions and examples from the source (2026-12-15 page,
round 4)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import namoh_text as T  # noqa: E402


def test_amis_phrase_cut_with_and_without_translation():
    assert T.kind_of("脊樑，中樑。'alinongnongan no loma'.房屋的脊樑。") == "A"
    assert T.cut_amis("脊樑，中樑。'alinongnongan no loma'.房屋的脊樑。") == ("脊樑，中樑。", "'alinongnongan no loma'.", "房屋的脊樑。")
    assert T.cut_amis("敲鑼。Mitomtom to rarekongan.") == ("敲鑼。", "Mitomtom to rarekongan.", None)


def test_bible_verses_cut_and_trailing_text_dropped():
    d = "正在被纏繞。“mifedfed ko towaso no patay i takowanan”「死亡的絞繩環繞著我」 （詩116：3）以軸為中心把線綁成線團（線球）。燻趕蚊子。"
    assert T.kind_of(d) == "B"
    head, verses, junk = T.cut_bible(d)
    assert head == "正在被纏繞。"
    assert verses == [("mifedfed ko towaso no patay i takowanan", "死亡的絞繩環繞著我", "詩116：3")]
    assert junk == "以軸為中心把線綁成線團（線球）。燻趕蚊子"
    # closing ’’ instead of ” (mi'mi'en), and two verses with text after them (nalacolan)
    assert T.cut_bible("輕壓！摸一摸！搓揉！“Mi'mi'en kako a mipalita hana!’’「摸一摸我，你們就知道」（路24：9）。")[1] == \
        [("Mi'mi'en kako a mipalita hana!", "摸一摸我，你們就知道", "路24：9")]
    n = T.cut_bible("古老所在地，廢墟，故土。“O mamiliaw ko finawlan namo a patireng to nano nalacolan i iya ho” 「你們在廢墟中重建城牆，重修房屋。」（賽 58：12） “O mamaaro' no finawlan koya nano nalacolan a niyaroaro” 「你的人民仍要回歸故土。」（賽 54：3） 被遺留下來的某種事物。")
    assert len(n[1]) == 2 and n[2] == "被遺留下來的某種事物"


def test_formula_and_appendix():
    assert T.is_formula("+動詞詞根+ en(G) = aka +動詞詞根+")
    assert not T.is_formula("tomoko = moko棲息。")
    assert T.drop_appendix("我（第一人稱單數主格正讀法）（參閱附錄Ⅰ. 人稱代名詞）。") == "我（第一人稱單數主格正讀法）。"
    assert T.drop_appendix("我們（第一人稱複數排他性主格正讀法）（參閱附錄Ⅰ. 人稱代名詞，ami是kami的簡讀法）。") == \
        "我們（第一人稱複數排他性主格正讀法）（ami是kami的簡讀法）。"
    assert T.drop_appendix("他們、牠們、它們（第三人稱複數主格正讀法，台東地區用語）（參閱附錄") == "他們、牠們、它們（第三人稱複數主格正讀法，台東地區用語）"
    assert T.drop_appendix("（受格）；這是、這個，這位，參閱附錄Ⅱ. 指示代名詞。") == "（受格）；這是、這個，這位。"


def test_eq_kinds_and_sides():
    assert T.eq_kind("ma'akonal(S) = ma'anal(Sn)") == "W"
    assert T.eq_kind("'adawang (Sn) = sefi (S) = talo'an(N) = soraratan(T)") == "W"   # space before the code
    assert T.eq_kind("Ma'akonalay = ma'analay a tamdaw") == "M"
    assert T.eq_kind("Tayni caira a mapolong = mapolong cangra a tayni") == "S"
    assert T.eq_kind("Hamatini(=samatini) han nira") == "P"
    assert T.drop_eq_parens("Mitatoy(= miawit) to fokeloh a mipateka'") == "Mitatoy to fokeloh a mipateka'"
    assert T.drop_eq_parens("O kalasimeday(=halisimeday a tamdaw ciira") == "O kalasimeday(=halisimeday a tamdaw ciira"
    assert T.split_sides("'alofo = dofot(T F) = tafolod(Sn)") == [
        ("'alofo", "'alofo", []), ("dofot(T F)", "dofot", ["T", "F"]), ("tafolod(Sn)", "tafolod", ["Sn"])]


def test_parens_to_note():
    # round 6, def-labels "B" + note "Everything in parentheses for these four should go to a note."
    assert T.parens_to_note("我（第一人稱單數主格正讀法）。") == ("我。", ["第一人稱單數主格正讀法"])
    assert T.parens_to_note("我們，對我們（包括聽者）（第一人稱多數受格）。") == ("我們，對我們（包括聽者）。", ["第一人稱多數受格"])
    assert T.parens_to_note("（受格）；這是、這個，這位。", every=True) == ("這是、這個，這位。", ["受格"])
    assert T.parens_to_note("我們（第一人稱複數排他性主格正讀法）（ami是kami的簡讀法）。", every=True) == \
        ("我們。", ["第一人稱複數排他性主格正讀法", "ami是kami的簡讀法"])
    assert T.parens_to_note("房子（台閩借詞）。") == ("房子（台閩借詞）。", [])


def test_negation():
    # the maintainer's examples, 2026-12-16
    assert T.negation_differs("壞", "不好") and not T.negation_differs("不好", "沒有好")
    assert T.negated("不知") and T.negated("沒有命中") and T.negated("別走")
    assert not T.negated("別人的東西") and not T.negated("特別") and not T.negated("告別") and not T.negated("區別")
    assert not T.negated("去（不）")                       # a bracketed 不 is not looked at
    assert T.negated("not.good") and T.negated("don't") and not T.negated("good")
    assert not T.negated("cannot") and not T.negated("never") and not T.negated("no")
    assert T.negation_differs("not.good", "壞") and not T.negation_differs("not.good", "不好")


def test_spelling_variant_rule():
    # round 15, pol028-spell note: glottal stops, a lengthened vowel, up to 2 letters changed (at most 1/3),
    # one letter added with at most one changed; each clause on its own
    assert T.spelling_variant("fa'ilo", "failo") == "glottal stop added or removed"
    assert T.spelling_variant("maan", "man") == "vowel lengthened"
    assert T.spelling_variant("cinihol", "manihol") == "2 letter(s) changed"
    assert T.spelling_variant("aw", "ay") is None                       # 1 of 2 letters is more than 1/3
    assert T.spelling_variant("misanoPangcah", "misanoPanagcah") == "one letter added"
    assert T.spelling_variant("fongid", "fohid") == "one letter added, one changed"
    assert T.spelling_variant("abc", "abcdef") is None
    assert T.spelling_variant("tina", "tina") is None


def test_negation_pair():
    # round 15, negation note: "pairs of "X" and "neg X". So 說話 VS 不說話"
    assert T.negation_pair("說話", "不說話") == "說話"
    assert T.negation_pair("好", "不好") == "好"
    assert T.negation_pair("good", "not good") == "good"
    assert T.negation_pair("散發微辣味。", "一點辣味也沒有。") is None
    assert T.negation_pair("壞", "不好") is None
    assert T.negation_pair("沒收，佔為己有。", "順手帶走") is None
    assert T.negation_pair("不期而遇，邂逅，相會。", "相互交會，相遇") is None
    assert T.negation_pair("別人的", "人的") is None


def test_cut_definition_round16():
    # derived word with its meaning
    assert T.cut_definition("脫線。malefat脫線，裂開，扇開（衣服）。") == ("脫線。", [("malefat", "脫線，裂開，扇開（衣服）。")])
    # the year belongs to the Chinese (defs-phrase note)
    assert T.cut_definition("屠殺；用石塊擊斃。Mifenges to Sizek ko Ripon i Musya i 1930 a miheca. 1930年日本人在霧社屠殺賽迪克族人。") == \
        ("屠殺；用石塊擊斃。", [("Mifenges to Sizek ko Ripon i Musya i 1930 a miheca.", "1930年日本人在霧社屠殺賽迪克族人。")])
    # a full-width ！ right after the Amis ends the Amis sentence
    assert T.cut_definition("等著瞧！Tana:men! Matadifas no mako ano hacowaay kiso！等著瞧！有一天我會超越你。") == \
        ("等著瞧！", [("Tana:men! Matadifas no mako ano hacowaay kiso！", "等著瞧！有一天我會超越你。")])
    # an "=" list and a trailing word with no Chinese
    assert T.cut_definition("甘甜。micedem = koesan甘甜。")[1] == [("micedem = koesan", "甘甜。")]
    assert T.cut_definition("開刀，解剖，動手術。cadi'ci'") == ("開刀，解剖，動手術。", [("cadi'ci'", "")])
    assert T.cut_definition("沒有阿美語。") is None


def test_readings_split_numbered_translations():
    assert T.readings("㊀正在起來。㊁站者，站起來的人。") == ["正在起來。", "站者，站起來的人。"]
    assert T.readings("不對，這不是我的。㊁沒有命中。") == ["不對，這不是我的。㊁沒有命中。"]


def test_cut_definition_quotes_round17():
    # round 17: the round-16 cut left 「’’＂他一發令…」 and a translation 「＂」; quotation marks go with the Amis
    head, pairs = T.cut_definition("波浪，浪濤。‘‘Macokacok, malikelon, mihakelong to pilaing no tapelik’’＂他一發令，柱風呼嘯，浪濤翻騰＂（詩106：25）。")
    assert head == "波浪，浪濤。"
    assert pairs == [("Macokacok, malikelon, mihakelong to pilaing no tapelik", "＂他一發令，柱風呼嘯，浪濤翻騰＂（詩106：25）。")]
    head, pairs = T.cut_definition("權益。＂Panokayen ko sera niyam＂ sanay a longoc i, o satodong no misaPangcahay ko 'orip a tamdaw. ＂還我土地＂的要求是原住民的權益。")
    assert head == "權益。"
    assert pairs == [("＂Panokayen ko sera niyam＂ sanay a longoc i, o satodong no misaPangcahay ko 'orip a tamdaw.", "＂還我土地＂的要求是原住民的權益。")]
    # a quotation the book never closes: as before
    head, pairs = T.cut_definition("置於否定詞之後表示尚未，還沒如 ＂caay ho katayni ciira = awaay ho a tayni ciira他尚未來。")
    assert head == "置於否定詞之後表示尚未，還沒如 ＂"
    assert pairs == [("caay ho katayni ciira = awaay ho a tayni ciira", "他尚未來。")]
