"""200 search questions for phase 4, written on 2 Jan 2027 before the new search was built and before any result was seen.
Half are for practice (they may be read and used to improve search). Half are locked: only the score is looked at until the work is finished.
Line: question | any of these dishes is a right answer.   Groups: spelling, local name, description, sentence, script"""
import json, random
from pathlib import Path
TEXT = {"spelling": """
kande pohe|Kanda poha
pittla|Pithla
saabudana khichadi|Sabudana khichdi
thalipit|Thalipeeth
missal paav|Misal pav
batata wada pav|Vada pav
pooran poli|Puran poli (small)
shreekhand|Shrikhand
solkadi|Solkadhi
bharleli wangi|Bharli vangi
mutki usal|Matki usal
komdi rassa|Kombdi rassa
kotimbir wadi|Kothimbir vadi (shallow fried)
bhaakri jwari|Jowar bhakri
kolhapuri tambada rassa|Tambda rassa
masaale bhaath|Masale bhaat
ukdiche modak|Ukadiche modak
aluvadi|Alu vadi
pesaratu|Pesarattu,Pesarattu upma
gutti vankaaya koora|Gutti vankaya kura
gonguura pachhadi|Gongura pachadi
dadhojanam|Daddojanam
pulihoora|Pulihora,Nimmakaya pulihora,Mamidikaya pulihora
chakara pongal|Chakkera pongali
natukodi pulusu|Natu kodi pulusu
bendakai vepudu|Bendakaya vepudu
sarvapindi|Sarva pindi
raagi sankati|Ragi sangati
gunta pongadalu|Gunta ponganalu
royala iguru|Royyala iguru
chapala pulusu|Chepala pulusu,Nellore chepala pulusu
semya upma|Semiya upma
punukulu|Punugulu
sunni undalu|Sunnundalu
rajmah|Rajma masala
choley|Chole
paalak panner|Palak paneer
mattar panir|Matar paneer
baigan ka bhartha|Baingan bharta,Matar baingan bharta
alu parantha|Aloo paratha
bhendi masala|Bhindi masala,Bhendichi bhaji
sarso da saag|Sarson ka saag
makke di roti|Makki ki roti
daal makhni|Dal makhani (light)
gaajar ka halva|Gajar halwa
kaali dal|Sabut urad dal,Dal makhani (light),Maa chole di dal
methi thepala|Methi thepla
dhokala|Dhokla
butter chiken|Butter chicken
missy roti|Missi roti
""", "local name": """
mushroom matar|Matar mushroom
pohe with dahi|Dahi poha
chawli chi usal|Chavli usal
lobhia|Lobia curry,Chavli usal,Alasandala kura
toor dal amti|Amti,Shevgyachi amti
dudhi bhopla|Dudhi chana dal bhaji,Dudhi thalipeeth,Dudhi halwa,Lauki sabzi
bhopla bhaji|Lal bhoplyachi bhaji,Kaddu ki sabzi,Bhoplyache bharit
shepu or spinach varan|Palak varan
karela sabzi|Karlyachi bhaji,Kakarakaya vepudu,Kakarakaya pulusu
turai ki sabji|Tori sabzi,Dodkyachi bhaji,Beerakaya kura
shimla mirch aloo|Aloo shimla mirch,Bharwa shimla mirch
suran|Suranachi bhaji
arvi|Sookhi arbi,Chamadumpa vepudu,Chamadumpala pulusu
kundru|Tendli bhaji,Dondakaya vepudu,Dondakaya kobbari karam
chaulai saag|Lal math bhaji,Thotakura vepudu,Thotakura pappu
kathal ki sabzi|Phanasachi bhaji
kachha kela sabzi|Kachya kelyachi bhaji,Aratikaya vepudu,Aratikaya ava pettina kura
sahjan curry|Shevga rassa,Mulakkada tomato kura,Shevgyachi amti
chikoo or sapota|Chikoo
sitaphal|Custard apple
peru fruit|Guava
mosambi juice fruit|Mosambi
fulka|Phulka / roti
chaach|Buttermilk (chaas),Majjiga
jaljeera or nimbu paani|Lemon water without sugar
kairi panha|Aam panna
murmura|Sukhi bhel,Kolhapuri bhadang
phool makhana|Makhana, roasted
ande ki bhurji|Anda bhurji,Palak mushroom egg bhurji
machhi fry|Chepala vepudu,Surmai fry,Bangda fry,Paplet fry,Bombil fry
jhinga masala|Kolambi masala,Royyala iguru,Kolambi rassa,Royyala vepudu
bombay duck|Bombil fry
kothmir pudina chutney|Pudina dhaniya chutney
allam chutney|Allam pachadi
nuvvula podi or til powder|Nuvvula podi,Tilachi chutney
majjiga charu|Majjiga pulusu,Takachi kadhi,Kadhi (without pakora)
anapakaya pappu|Sorakaya pappu
pesara dosa|Pesarattu,Pesarattu upma
godhuma roti|Phulka / roti,Ghadichi poli
kurma chicken|Chicken korma
""", "description": """
rice with lemon and peanuts|Nimmakaya pulihora
stuffed okra|Bharwa bhindi
fermented steamed cake made of besan|Dhokla
thick curd sweetened with sugar|Shrikhand
rice cooked with buttermilk or curd|Daddojanam
flatbread stuffed with radish|Mooli paratha
mashed smoky eggplant|Baingan bharta,Khandeshi vangyache bharit,Matar baingan bharta
steamed dumpling with coconut and jaggery inside|Ukadiche modak
green gram pancake|Pesarattu,Moongache dhirde,Moong dal chilla with paneer,Moong chilla, dal stuffed
sprouts in spicy gravy with bread|Misal pav
pumpkin with yogurt|Bhoplyache bharit
dal made with raw mango|Mamidikaya pappu,Ambe dal
cabbage patties steamed|Kobichi vadi
drink made with finger millet|Nachni ambil,Ragi java
horse gram soup|Ulava charu
crab gravy|Khekda rassa,Peethala pulusu
bread made from maize flour|Makki ki roti
lotus root sabzi|Kamal kakdi curry
chilli peanut pounded chutney|Hirvi mirchi thecha
potato filled capsicum|Bharwa shimla mirch
broken wheat with milk|Meetha daliya
rice balls with ragi|Ragi sangati
tomato filled with paneer|Bharwa tamatar
clams curry|Tisrya masala
curry made of besan cakes|Patvadi rassa
roasted brinjal in tamarind water|Vankaya pachi pulusu
egg and bottle gourd|Sorakaya guddu kura
liver fry|Mutton kaleji
sardine curry|Tarli tikhle
chapati leftover dish|Phodnichi poli
black eyed bean fritters|Bobbarla vada (shallow fried)
noodles with vegetables in milk or upma style|Semiya upma,Veg hakka noodles
mustard fish curry|Rohu fish curry
minced meat with green peas|Keema matar,Mutton kheema
creamy paneer with fenugreek|Methi malai paneer
spicy coconut chutney powder with garlic|Lasun khobra chutney
salad with raw cabbage|Kobichi pachadi
milk sweet with vermicelli|Semiya payasam
corn soup|Sweet corn soup
five lentils together|Panchmel dal
""", "sentence": """
how do you make kadhi at home|Takachi kadhi,Kadhi (without pakora),Majjiga pulusu
please tell me sambhar recipe|Sambar
my mother in law makes varan falan how to make|Varanphal
I want to learn bhadang|Kolhapuri bhadang
can you give puri bhaji wali aloo curry|Bangaladumpa kura,Batata bhaji,Aloo ki sabzi
I have brinjal and potato at home what can I make|Vangi batata rassa,Vankaya bangaladumpa kura
leftover rice what to do with it|Phodnicha bhaat
something with jackfruit|Phanasachi bhaji
we bought raw bananas how to cook|Kachya kelyachi bhaji,Aratikaya vepudu,Aratikaya ava pettina kura
is there anything with flax seeds|Javas chutney,Avisa ginjala podi,Mixed seeds
what do telugu people eat with gongura and mutton|Gongura mamsam
my son wants pizza at home|Veg tawa pizza,Paneer tawa pizza,Chicken tawa pizza
upma but with millets|Korralu upma,Jonna rava upma
how is ragi malt prepared|Ragi java,Nachni ambil
I want a raita with boondi or cucumber|Cucumber raita,Kakdi koshimbir
which sabzi goes with sem beans|Sem aloo,Ghevda bhaji,Chikkudukaya kura
white wali mutton gravy of kolhapur|Pandhra rassa
tell me healthy laddu with ragi|Nachni ladoo
want to cook cauliflower whole|Gobi musallam
paneer butter wali sabji|Paneer makhani,Shahi paneer
how to make soft idlis|Idli,Ragi idli,Jonna idli,Rava idli
give me recipe of the til gul sweet for sankranti|Tilgul ladoo,Gul poli,Nuvvula laddu
ganpati special sweet dumplings|Ukadiche modak
fasting rotla or thalipeeth for ekadashi|Upvasache thalipeeth
can I get recipe for tomato rasam|Tomato charu,Tomato saar
what can I make using sattu|Sattu paratha,Sattu drink (namkeen)
dosa without rice using jowar|Jonna dosa
chicken with pepper andhra style|Miriyala kodi
I got fresh prawns from market|Kolambi masala,Kolambi rassa,Royyala iguru,Royyala vepudu,Kolambi bhaat,Royyala pulao,Gongura royyalu
kids tiffin roll with egg|Egg roti roll
""", "script": """
कांदा पोहे|Kanda poha
साबुदाणा खिचडी|Sabudana khichdi
भरली वांगी|Bharli vangi
पिठलं|Pithla,Kulith pithla,Takatla pithla
वरण भात|Varan,Steamed rice
मिसळ पाव|Misal pav
थालीपीठ|Thalipeeth
ज्वारीची भाकरी|Jowar bhakri
पुरणपोळी|Puran poli (small)
मटकी उसळ|Matki usal
कोंबडी रस्सा|Kombdi rassa
भेंडीची भाजी|Bhendichi bhaji
अळूवडी|Alu vadi
सोलकढी|Solkadhi
राजमा|Rajma masala
पालक पनीर|Palak paneer
आलू पराठा|Aloo paratha
दाल तड़का|Dal tadka
छोले|Chole
बैंगन का भरता|Baingan bharta,Matar baingan bharta
मूंग दाल|Dhuli moong dal,Mugache varan,Sabut moong dal
गाजर का हलवा|Gajar halwa
भिंडी मसाला|Bhindi masala
अंडा करी|Anda curry
मटर पनीर|Matar paneer
बटर चिकन|Butter chicken
रोटी|Phulka / roti
खीर|Rice kheer
పెసరట్టు|Pesarattu,Pesarattu upma
గుత్తి వంకాయ కూర|Gutti vankaya kura
గోంగూర పప్పు|Gongura pappu
పులిహోర|Pulihora,Nimmakaya pulihora,Mamidikaya pulihora
కోడి కూర|Kodi kura
చేపల పులుసు|Chepala pulusu,Nellore chepala pulusu
ఇడ్లీ|Idli
టమాటా పప్పు|Tomato pappu
బెండకాయ వేపుడు|Bendakaya vepudu
సాంబార్|Sambar
రాగి సంగటి|Ragi sangati
ఉప్మా|Upma
"""}
TRICKY = ["Moong chilla, dal stuffed", "Makhana, roasted"]


def parse():
    from planner.library import load
    names = set(load().dish); out = []
    for group, text in TEXT.items():
        for line in text.strip().splitlines():
            q, a = line.split("|"); 
            for t in TRICKY: a = a.replace(t, t.replace(",", ";"))
            want = [x.replace(";", ",").strip() for x in a.split(",")]; assert set(want) <= names, (q, set(want) - names); out.append({"group": group, "question": q, "expect": want})
    return out


if __name__ == "__main__":
    import sys
    here = Path(__file__).parent; sys.path[:0] = [str(here.parent)]; rows = parse(); assert len(rows) == 200, len(rows); r = random.Random(42)
    for g in TEXT:
        mine = [x for x in rows if x["group"] == g]; r.shuffle(mine)
        for i, x in enumerate(mine): x["half"] = "practice" if i < len(mine) // 2 else "locked"
    (here / "search_set.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8"); print(len(rows))
