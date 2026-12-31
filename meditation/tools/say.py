"""How to say the names and terms: Kokoro's phonetic alphabet, and the same thing in ARPAbet for Fish Audio."""
import re
SAY = {'Patanjali': 'pətˈʌnʤəli', 'Ananta': 'ənˈʌntə', 'Ah': 'ˈɑ', 'Oo': 'ˈu', 'Mm': 'ˈmm'}
# Names and terms in the talks, in Kokoro's phonetic alphabet (A = ay, I = eye, O = oh, W = ow, ʤ = j, ʧ = ch)
SAY.update(dict(l.split(' = ') for l in """
Yājñavalkya = jˌɑɡnjəvˈʌlkjə
Maitreyī = mItɹˈAi
Gārgī = ɡˈɑɹɡi
Kātyāyanī = kɑtjˈɑjəni
Janaka = ʤˈʌnəkə
Videha = vɪdˈAhə
Bṛhadāraṇyaka = bɹˌɪhədˈɑɹənjəkə
Upaniṣad = upˈʌnɪʃəd
Upaniṣads = upˈʌnɪʃədz
Vedānta = vAdˈɑntə
Mahāvīra = məhˌɑvˈiɹə
Ācārāṅga = ˌɑʧɑɹˈɑŋɡə
Sūtra = sˈutɹə
Lāḍha = lˈɑdə
sāl = sˈɑl
kevala = kˈAvələ
Nigaṇṭhas = nɪɡˈʌntəz
Āḷāra = ɑlˈɑɹə
Kālāma = kɑlˈɑmə
samatha = sˈʌmətə
vipassanā = vɪpˈʌsənə
Vipassanā = vɪpˈʌsənə
Passanā = pˈʌsənə
Paṭācārā = pətˌɑʧˈɑɹə
Dhammadinnā = dˌʌmədˈɪnə
Therīgāthā = tˌɛɹiɡˈɑtə
nibbāna = nɪbˈɑnə
Visākha = vɪsˈɑkə
Zhuangzi = ʤwˈɑŋzə
Zhuang = ʤwˈɑŋ
Zhou = ʤˈO
Meng = mˈʌŋ
Chu = ʧˈu
Ziqi = zˌɪʧˈi
Patañjali = pətˈʌnʤəli
Vyāsa = vjˈɑsə
Maas = mˈɑs
sthira = stˈɪɹə
sukha = sˈʊkə
samādhi = səmˈɑdi
kaivalya = kIvˈʌljə
Bodhidharma = bˌOdɪdˈɑɹmə
Huike = hwˌAkˈʌ
Huisi = hwˌAsˈʌ
Luoyang = lwˌOjˈɑŋ
Daoxuan = dˌWʃuˈɛn
Zhiyi = ʤˌɜɹjˈi
Tiantai = tjˌɛntˈI
Nanjing = nˌɑnʤˈɪŋ
Chen Zhen = ʧˈʌn ʤˈʌn
Milarepa = mˌɪləɹˈApə
Tsangnyön = tsˌɑŋnjˈʊn
Tsang = tsˈɑŋ
Dōgen = dˈOɡɛn
Sōtō = sˈOtO
Lalla = lˈʌlə
Lal = lˈʌl
Ded = dˈɛd
Grierson = ɡɹˈɪɹsən
Śaiva = ʃˈIvə
Vijñāna = vɪɡnjˈɑnə
Bhairava = bˈIɹəvə
Kashmir = kˌæʃmˈɪɹ
Venkataraman = vˌɛŋkətəɹˈʌmən
Madurai = mˌʌdʊɹˈI
Arunachala = ˌʌɹunˈɑʧələ
satipaṭṭhāna = sˌʌtɪpətˈɑnə
anupassī = ˌʌnʊpˈʌsi
Pāli = pˈɑli
Ānanda = ˈɑnəndə
dukkha = dˈʊkə
Dukkha = dˈʊkə
anicca = ənˈɪʧə
Anicca = ənˈɪʧə
anattā = ənˈʌtə
Anālayo = ənˈɑləjO
jhānas = ʤˈɑnəz
Visuddhimagga = vɪsˌʊdɪmˈʌɡə
Susīma = sʊsˈimə
Nārada = nˈɑɹədə
Ledi = lˈAdi
Sayadaw = sˌIədˈɔ
sayadaw = sˌIədˈɔ
Mingun = mˈɪŋɡun
Mahāsi = məhˈɑsi
Saya Thetgyi = sˈɑjə θˈɛtʤi
U Ba Khin = ˈu bˈɑ kˈɪn
Goenka = ɡOˈɛŋkə
Pa Auk = pˈɑ ˈWk
Kumārajīva = kʊmˌɑɹəʤˈivə
Soṇa = sˈOnə
Buddhaghosa = bˌʊdəɡˈOsə
Sāriputta = sˌɑɹɪpˈʊtə
arahant = ˈʌɹəhˌʌnt
Theravāda = tˌɛɹəvˈɑdə
""".strip().split('\n')))
NAMES = re.compile(r"\b(" + '|'.join(sorted(map(re.escape, SAY), key=len, reverse=True)) + r")('s)?\b")

ARPA = dict(l.split() for l in """A EY|I AY|O OW|W AW|Y OY|ʤ JH|ʧ CH|ʌ AH|ə AH|ɑ AA|æ AE|ɛ EH|ɪ IH|i IY|u UW|ʊ UH|ɔ AO|ɡ G|ɹ R|ŋ NG|ʃ SH|ʒ ZH|θ TH|ð DH|j Y|h HH
p P|b B|t T|d D|k K|f F|v V|s S|z Z|m M|n N|l L|w W""".replace('\n', '|').split('|'))
VOWELS = {'EY', 'AY', 'OW', 'AW', 'OY', 'AH', 'AA', 'AE', 'EH', 'IH', 'IY', 'UW', 'UH', 'AO', 'ER'}

def arpabet(p):
    """One word: the stress mark stands before its vowel, and every vowel gets 0, 1 or 2."""
    out, stress = [], '0'
    p = p.replace('ɜɹ', 'ɜ')
    for c in p:
        if c in 'ˈˌ': stress = '12'['ˈˌ'.index(c)]; continue
        x = 'ER' if c == 'ɜ' else ARPA[c]
        if x in VOWELS: out.append(x+stress); stress = '0'
        else: out.append(x)
    return ' '.join(out)
