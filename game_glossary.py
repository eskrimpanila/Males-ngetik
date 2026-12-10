"""
Glosarium Game Terkini 2026 & Pencocok Fonetik/Cadel Ringan (100% Python standar, <0.2 ms/kalimat).

Arsitektur 3 lapis:
1. Alias eksak salah-dengar Whisper/cadel -> ejaan resmi (mis. 'mafuika' -> 'Mavuika', 'kaltetia' -> 'Cartethyia').
2. Pencocok fonetik cerdas + jarak Levenshtein (cadel R/L, F/V, C/S/Z, K/Q, Th/T) untuk nama karakter & istilah
   game >= 5 huruf, dilindungi perisai kosakata umum bahasa Indonesia agar kata sehari-hari tidak pernah berubah.
3. Generator hotwords terfokus untuk faster-whisper (bukan initial_prompt!) & konteks ringkas untuk LLM polish.
"""

import re
import threading

# ---------------- Paket Glosarium Game 2026 ----------------
# Tiap paket berisi:
#   "label"   : nama tampil di Pengaturan
#   "canon"   : daftar nama karakter / istilah resmi (dipakai untuk hotwords, fuzzy fonetik, & konteks LLM)
#   "aliases" : peta salah-dengar umum -> bentuk resmi (hanya token yang TIDAK bentrok dengan kata Indo umum)

GAME_GLOSSARY_PACKS = {
    "umum": {
        "label": "Umum & Slang Game ID",
        "canon": [
            "gacha", "pity", "soft pity", "hard pity", "rate off", "rate on", "banner", "reroll",
            "hypercarry", "Sub-DPS", "healer", "shielder", "debuffer", "crowd control",
            "cooldown", "Crit Rate", "Crit Damage", "Energy Recharge", "Elemental Mastery",
            "powercreep", "speedrun", "hitbox", "i-frame", "parry", "glass cannon",
            "jungler", "roamer", "midlaner", "goldlaner", "EXPlaner", "clutch", "smurf",
            "nerf", "buff", "meta", "farming", "grinding", "dungeon", "stutter", "Discord", "Twitch", "esports",
        ],
        "aliases": {
            "gaca": "gacha", "gacah": "gacha", "gacha": "gacha",
            "soft piti": "soft pity", "hard piti": "hard pity",
            "ret off": "rate off", "ret on": "rate on",
            "rirol": "reroll", "rerol": "reroll",
            "hiperkeri": "hypercarry", "hyper carry": "hypercarry", "sub dps": "Sub-DPS",
            "hiler": "healer", "shilder": "shielder", "silder": "shielder",
            "dibaffer": "debuffer", "debaf": "debuff", "crowd kontrol": "crowd control",
            "kuldaun": "cooldown", "kuldon": "cooldown", "cool down": "cooldown",
            "krit ret": "Crit Rate", "crit ret": "Crit Rate", "krit rate": "Crit Rate",
            "krit demej": "Crit Damage", "crit demej": "Crit Damage", "krit damage": "Crit Damage",
            "energi ricaj": "Energy Recharge", "energy ricaj": "Energy Recharge",
            "powerkrip": "powercreep", "power krip": "powercreep",
            "spidran": "speedrun", "speed ran": "speedrun",
            "hitboks": "hitbox", "hit box": "hitbox",
            "ai frem": "i-frame", "iframe": "i-frame",
            "jangler": "jungler", "junggler": "jungler", "janggler": "jungler",
            "romer": "roamer", "mid laner": "midlaner", "gold laner": "goldlaner",
            "exp laner": "EXPlaner", "ex planer": "EXPlaner", "eksplainer": "EXPlaner",
            "klac": "clutch", "klatch": "clutch",
            "smurfing": "smurfing", "nerp": "nerf", "nerf": "nerf",
            "diskord": "Discord", "diskort": "Discord",
            "tuic": "Twitch", "twich": "Twitch", "isport": "esports", "esport": "esports",
            "tierlist": "tier list", "tir lis": "tier list",
            "push reng": "push rank", "pus reng": "push rank", "push rank": "push rank",
        },
    },
    "genshin": {
        "label": "Genshin Impact (Natlan/Nod-Krai/Snezhnaya 2026)",
        "canon": [
            "Genshin Impact", "Mavuika", "Citlali", "Xilonen", "Chasca", "Kinich", "Mualani", "Ororon", "Kachina",
            "Skirk", "Escoffier", "Varesa", "Ineffa", "Flins", "Lauma", "Aino", "Nicole Reeyn", "Varka",
            "Durin", "Columbina", "Jahoda", "Nefer", "Linnea", "Illugi", "Anastasya", "Tsaritsa", "Sandrone",
            "Danica", "Vodyanitsa", "Alyosha", "Odette", "Capitano", "Dottore", "Pierro", "Pantalone", "Pulcinella",
            "Furina", "Neuvillette", "Arlecchino", "Clorinde", "Navia", "Wriothesley", "Sigewinne", "Lyney", "Lynette",
            "Raiden Shogun", "Nahida", "Zhongli", "Kazuha", "Hu Tao", "Yelan", "Ayaka", "Wanderer", "Tartaglia",
            "Alhaitham", "Nilou", "Cyno", "Tighnari", "Dehya", "Baizhu", "Kokomi", "Ganyu", "Shenhe", "Yae Miko",
            "Keqing", "Diluc", "Bennett", "Xiangling", "Xingqiu", "Fischl", "Sucrose", "Chevreuse", "Xianyun", "Chiori",
            "Natlan", "Nod-Krai", "Snezhnaya", "Fontaine", "Sumeru", "Inazuma", "Liyue", "Mondstadt",
            "Primogem", "Spiral Abyss", "Imaginarium Theater", "Hexenzirkel", "Fatui", "Archon", "Constellation",
        ],
        "aliases": {
            "gensin": "Genshin", "jensin": "Genshin", "genshin impak": "Genshin Impact", "gensin impak": "Genshin Impact",
            "mafuika": "Mavuika", "mavika": "Mavuika", "mawuika": "Mavuika", "mafuica": "Mavuika",
            "sitlali": "Citlali", "citlaly": "Citlali", "sitlaly": "Citlali",
            "silonen": "Xilonen", "ksilonen": "Xilonen", "zilonen": "Xilonen",
            "caska": "Chasca", "chaska": "Chasca", "kinik": "Kinich", "kinic": "Kinich",
            "mualany": "Mualani", "orolon": "Ororon", "kacina": "Kachina",
            "skilk": "Skirk", "skerk": "Skirk", "eskofier": "Escoffier", "eskofie": "Escoffier",
            "faresa": "Varesa", "inefa": "Ineffa", "flin": "Flins",
            "farka": "Varka", "kolumbina": "Columbina", "columbinah": "Columbina",
            "tsarisa": "Tsaritsa", "saritsa": "Tsaritsa", "sandron": "Sandrone",
            "kapitano": "Capitano", "dotore": "Dottore",
            "furinah": "Furina", "purina": "Furina",
            "neuvilet": "Neuvillette", "neufilet": "Neuvillette", "noivilet": "Neuvillette",
            "nevilet": "Neuvillette", "neuvilete": "Neuvillette",
            "arlecino": "Arlecchino", "arlechino": "Arlecchino", "arlekino": "Arlecchino",
            "klorinde": "Clorinde", "clorind": "Clorinde", "klorind": "Clorinde",
            "riotesli": "Wriothesley", "wriotesli": "Wriothesley", "raiosli": "Wriothesley",
            "sigewin": "Sigewinne", "raiden sogun": "Raiden Shogun", "zongli": "Zhongli", "jongli": "Zhongli",
            "kazuah": "Kazuha", "hutao": "Hu Tao", "hu tao": "Hu Tao",
            "alhaitam": "Alhaitham", "saino": "Cyno", "tignari": "Tighnari", "yae miko": "Yae Miko",
            "keqing": "Keqing", "kecing": "Keqing", "siangling": "Xiangling", "singqiu": "Xingqiu",
            "fisel": "Fischl", "fischl": "Fischl", "sukros": "Sucrose", "cevreuse": "Chevreuse",
            "sianyun": "Xianyun", "ciori": "Chiori",
            "nod krai": "Nod-Krai", "not krai": "Nod-Krai", "nodkrai": "Nod-Krai",
            "snejnaya": "Snezhnaya", "sneznaya": "Snezhnaya", "fonten": "Fontaine", "fontain": "Fontaine",
            "inazumah": "Inazuma", "liyue": "Liyue", "monstat": "Mondstadt", "mondstat": "Mondstadt",
            "primogem": "Primogem", "primojem": "Primogem", "spiral abis": "Spiral Abyss",
            "heksenzirkel": "Hexenzirkel", "arkon": "Archon",
        },
    },
    "hsr": {
        "label": "Honkai: Star Rail (Amphoreus 2026)",
        "canon": [
            "Honkai: Star Rail", "Aglaea", "Tribbie", "Mydei", "Castorice", "Anaxa", "Hyacine", "Cipher",
            "Phainon", "Hysilens", "Cerydra", "Cyrene", "Evernight", "Permansor Terrae",
            "Acheron", "Firefly", "Feixiao", "Sunday", "Fugue", "The Herta", "Aventurine", "Robin",
            "Boothill", "Jiaoqiu", "Lingsha", "Rappa", "Kafka", "Jingliu", "Dan Heng", "Imbibitor Lunae",
            "Silver Wolf", "Sparkle", "Black Swan", "Ruan Mei", "Topaz", "Fu Xuan", "Huohuo", "Luocha",
            "Seele", "Bronya", "Gepard", "Welt", "Himeko", "March 7th", "Dr. Ratio", "Argenti", "Yunli", "Moze",
            "Amphoreus", "Penacony", "Xianzhou", "Trailblazer", "Stellar Jade", "Light Cone", "Eidolon",
            "Simulated Universe", "Divergent Universe", "Apocalyptic Shadow", "Pure Fiction", "Memory of Chaos",
        ],
        "aliases": {
            "hongkai": "Honkai", "honkai star rel": "Honkai: Star Rail", "star rel": "Star Rail",
            "aglea": "Aglaea", "aglaia": "Aglaea",
            "tribi": "Tribbie", "tribbi": "Tribbie", "triby": "Tribbie",
            "maidei": "Mydei", "midei": "Mydei",
            "kastoris": "Castorice", "kastris": "Castorice", "castoris": "Castorice", "castorise": "Castorice",
            "anaksa": "Anaxa", "hyasin": "Hyacine", "hiasin": "Hyacine",
            "saifer": "Cipher", "sifer": "Cipher",
            "painon": "Phainon", "fainon": "Phainon", "phaynon": "Phainon",
            "hisilens": "Hysilens", "seridra": "Cerydra", "sairen": "Cyrene",
            "akeron": "Acheron", "aceron": "Acheron",
            "fireflai": "Firefly", "fairflai": "Firefly",
            "feisiao": "Feixiao", "feisyau": "Feixiao",
            "de herta": "The Herta", "afenturin": "Aventurine", "aventurin": "Aventurine",
            "buthil": "Boothill", "jiao qiu": "Jiaoqiu", "lingsa": "Lingsha",
            "jing liu": "Jingliu", "dan heng": "Dan Heng", "ruan mei": "Ruan Mei",
            "fu suan": "Fu Xuan", "fuxuan": "Fu Xuan", "luoca": "Luocha",
            "amforeus": "Amphoreus", "amporeus": "Amphoreus", "penakoni": "Penacony",
            "sianzhou": "Xianzhou", "stelar jed": "Stellar Jade", "lait kon": "Light Cone",
        },
    },
    "wuwa": {
        "label": "Wuthering Waves (Rinascita 2026)",
        "canon": [
            "Wuthering Waves", "WuWa", "Carlotta", "Roccia", "Phoebe", "Brant", "Cantarella", "Zani",
            "Ciaccona", "Cartethyia", "Lupa", "Phrolova", "Augusta", "Iuno", "Galbrena", "Qiuyuan", "Chisa",
            "Camellya", "Shorekeeper", "Jinhsi", "Changli", "Jiyan", "Yinlin", "Xiangli Yao", "Zhezhi",
            "Encore", "Verina", "Calcharo", "Jianxin", "Lingyang", "Rover", "Sanhua", "Mortefi", "Danjin", "Chixia",
            "Rinascita", "Huanglong", "Black Shores", "Resonator", "Astrite", "Convene",
            "Tacet Field", "Tower of Adversity", "Whimpering Wastes", "Forte Circuit", "Intro Skill", "Outro Skill",
        ],
        "aliases": {
            "wutering waves": "Wuthering Waves", "wutering wevs": "Wuthering Waves", "wuwa": "WuWa",
            "karlota": "Carlotta", "carlotah": "Carlotta", "roksia": "Roccia", "rocia": "Roccia",
            "fibi": "Phoebe", "pibi": "Phoebe", "kantarela": "Cantarella",
            "ciakona": "Ciaccona", "siakona": "Ciaccona",
            "kartetia": "Cartethyia", "kaltetia": "Cartethyia", "cartetia": "Cartethyia", "kartethia": "Cartethyia",
            "prolova": "Phrolova", "frolova": "Phrolova", "galbrenah": "Galbrena", "ciuyuan": "Qiuyuan",
            "kamelya": "Camellya", "kamelia": "Camellya", "cameliah": "Camellya",
            "sorkiper": "Shorekeeper", "shore keeper": "Shorekeeper",
            "jinshi": "Jinhsi", "jinsi": "Jinhsi", "chang li": "Changli", "cangli": "Changli",
            "yin lin": "Yinlin", "siangli yao": "Xiangli Yao", "jeji": "Zhezhi", "zezi": "Zhezhi",
            "ferina": "Verina", "kalkaro": "Calcharo", "calcaro": "Calcharo",
            "rinasita": "Rinascita", "rinacita": "Rinascita", "huanglong": "Huanglong",
            "astrit": "Astrite", "taset field": "Tacet Field",
        },
    },
    "zzz": {
        "label": "Zenless Zone Zero (2.x Yunkui Summit)",
        "canon": [
            "Zenless Zone Zero", "Yixuan", "Ju Fufu", "Pan Yinhu", "Hoshimi Miyabi", "Miyabi",
            "Astra Yao", "Evelyn", "Harumasa", "Yanagi", "Lighter", "Burnice", "Caesar", "Jane Doe",
            "Qingyi", "Zhu Yuan", "Ellen Joe", "Vivian", "Trigger", "Lycaon", "Koleda", "Nekomata",
            "Soukaku", "Bangboo", "Hollow Zero", "Shiyu Defense", "Deadly Assault",
            "Polychrome", "W-Engine", "Drive Disc", "Phaethon", "New Eridu", "Waifei Peninsula", "Yunkui Summit",
        ],
        "aliases": {
            "zenles": "Zenless", "zenless zon zero": "Zenless Zone Zero", "zenles zon zero": "Zenless Zone Zero",
            "yisuan": "Yixuan", "yi xuan": "Yixuan", "ju fufu": "Ju Fufu", "pan yinhu": "Pan Yinhu",
            "miabi": "Miyabi", "hosimi miyabi": "Hoshimi Miyabi",
            "astra yao": "Astra Yao", "efelin": "Evelyn", "harumasah": "Harumasa",
            "bernis": "Burnice", "burnis": "Burnice", "jen do": "Jane Doe",
            "cingyi": "Qingyi", "zu yuan": "Zhu Yuan", "ellen jo": "Ellen Joe", "elen jo": "Ellen Joe",
            "likaon": "Lycaon", "laikaon": "Lycaon", "nekomatah": "Nekomata", "sokaku": "Soukaku",
            "bangbu": "Bangboo", "holo zero": "Hollow Zero", "siyu defense": "Shiyu Defense",
            "polikrom": "Polychrome", "w engine": "W-Engine", "draf dis": "Drive Disc",
            "paeton": "Phaethon", "new eridu": "New Eridu", "yunkui samit": "Yunkui Summit",
        },
    },
    "mlbb": {
        "label": "Mobile Legends: Bang Bang (MLBB 2026)",
        "canon": [
            "Mobile Legends", "MLBB", "Hirara", "Marcel", "Obsidia", "Zetian", "Kalea", "Lukas", "Suyou", "Zhuxin",
            "Fanny", "Lancelot", "Gusion", "Hayabusa", "Kagura", "Lunox", "Valentina", "Beatrix", "Claude",
            "Brody", "Wanwan", "Karrie", "Granger", "Harith", "Julian", "Fredrinn", "Terizla", "Yu Zhong",
            "Benedetta", "Paquito", "Lapu-Lapu", "Khufra", "Tigreal", "Angela", "Floryn", "Mathilda", "Estes",
            "Diggie", "Franco", "Alucard", "Zilong", "Lesley", "Layla", "Arlott", "Novaria", "Ixia", "Nolan",
            "Mythic", "Mythical Honor", "Mythical Glory", "Mythical Immortal", "Land of Dawn",
            "Retribution", "Flicker", "Purify", "Vengeance", "Wipe Out",
        ],
        "aliases": {
            "mobil lejen": "Mobile Legends", "mobel lejen": "Mobile Legends", "mlbb": "MLBB",
            "hilala": "Hirara", "obsidiah": "Obsidia", "zetian": "Zetian", "suyo": "Suyou", "jusin": "Zhuxin",
            "fany": "Fanny", "lanselot": "Lancelot", "gusyon": "Gusion", "gusian": "Gusion",
            "hayabusha": "Hayabusa", "kagula": "Kagura", "lunoks": "Lunox", "falentina": "Valentina",
            "beatriks": "Beatrix", "klaud": "Claude", "wan wan": "Wanwan", "grenjer": "Granger",
            "harit": "Harith", "fredrin": "Fredrinn", "terisla": "Terizla", "yu zong": "Yu Zhong",
            "benedeta": "Benedetta", "pakuito": "Paquito", "kufra": "Khufra", "tigrel": "Tigreal",
            "florin": "Floryn", "matilda": "Mathilda", "digi": "Diggie", "franko": "Franco",
            "alukard": "Alucard", "lesli": "Lesley", "arlot": "Arlott", "nofaria": "Novaria",
            "mitik": "Mythic", "mitikal glori": "Mythical Glory", "mitikal imortal": "Mythical Immortal",
            "retribusyen": "Retribution", "fliker": "Flicker", "purifai": "Purify",
        },
    },
    "valorant": {
        "label": "Valorant (Agents 2026 & Callouts)",
        "canon": [
            "Valorant", "Hush", "Miks", "Veto", "Waylay", "Tejo", "Vyse", "Clove", "Deadlock", "Gekko", "Harbor",
            "Chamber", "KAY/O", "Reyna", "Breach", "Phoenix", "Cypher", "Brimstone", "Killjoy", "Viper",
            "Vandal", "Phantom", "Operator", "Sheriff", "Spectre",
            "Defuse", "Flawless", "Thrifty", "Wallbang", "Radiant", "Ascendant", "Icebox", "Fracture",
        ],
        "aliases": {
            "valoran": "Valorant", "paloran": "Valorant", "faloran": "Valorant",
            "weilai": "Waylay", "way ley": "Waylay", "teho": "Tejo", "fais": "Vyse",
            "klov": "Clove", "dedlok": "Deadlock",
            "geko": "Gekko", "cember": "Chamber", "kayo": "KAY/O",
            "reina": "Reyna", "bric": "Breach", "foniks": "Phoenix", "feniks": "Phoenix",
            "brimston": "Brimstone", "kiljoi": "Killjoy", "faiper": "Viper",
            "fandal": "Vandal", "fantom": "Phantom", "spektre": "Spectre",
            "difius": "defuse", "defius": "defuse", "wolbeng": "wallbang",
            "one tep": "one tap", "wan tep": "one tap", "asenden": "Ascendant",
        },
    },
    "endfield": {
        "label": "Arknights: Endfield & Gacha 2026",
        "canon": [
            "Arknights: Endfield", "Endministrator", "Perlica", "Chen Qianyu", "Wulfgard", "Avywenna",
            "Xaihi", "Lifeng", "Ardelia", "Gilberta", "Last Rite", "Laevatain", "Yvonne", "Talos-II",
            "Blue Archive", "Goddess of Victory: Nikke", "Azur Lane", "Punishing: Gray Raven",
            "Neverness to Everness", "Ananta", "Azur Promilia", "Silver Palace",
        ],
        "aliases": {
            "arknait": "Arknights", "arknaits": "Arknights", "enfil": "Endfield", "endfild": "Endfield",
            "enministrator": "Endministrator", "perlika": "Perlica", "wulfgart": "Wulfgard",
            "afiwena": "Avywenna", "ardeliah": "Ardelia", "laefaten": "Laevatain",
            "blu arkaif": "Blue Archive", "blue arkaif": "Blue Archive", "azur len": "Azur Lane",
        },
    },
    "aaa_pc": {
        "label": "PC / Console AAA 2025–2026 (MH Wilds, Marvel Rivals, GTA VI)",
        "canon": [
            "Monster Hunter Wilds", "Arkveld", "Rey Dau", "Gore Magala", "Palico", "Seikret", "Charge Blade",
            "Elden Ring Nightreign", "Malenia", "Messmer", "Radahn",
            "Marvel Rivals", "Psylocke", "Luna Snow", "GTA VI", "Vice City",
            "Hollow Knight: Silksong", "Delta Force", "Helldivers 2", "Black Myth: Wukong",
            "Palworld", "Minecraft", "Roblox", "League of Legends", "Counter-Strike 2",
        ],
        "aliases": {
            "monster hanter": "Monster Hunter", "monster hanter wails": "Monster Hunter Wilds",
            "arkfeld": "Arkveld", "paliko": "Palico",
            "elden ring naitrein": "Elden Ring Nightreign", "malenia": "Malenia", "mesmer": "Messmer", "radan": "Radahn",
            "marfel rifals": "Marvel Rivals", "sailok": "Psylocke",
            "silksong": "Silksong", "heldaifers": "Helldivers",
            "blek mit wukong": "Black Myth: Wukong", "palworl": "Palworld",
            "mainkraf": "Minecraft", "mainkraft": "Minecraft", "robloks": "Roblox",
            "kaunter straik": "Counter-Strike",
        },
    },
}

DEFAULT_GLOSSARY_PACKS = list(GAME_GLOSSARY_PACKS.keys())

# Perisai kata umum bahasa Indonesia & Inggris sehari-hari:
# fuzzy fonetik TIDAK PERNAH boleh mengubah kata-kata ini (nol false-positive di percakapan normal!)
_PROTECTED_COMMON_WORDS = frozenset((
    # Kata tugas & ganti umum
    "yang", "dan", "atau", "tapi", "tetapi", "karena", "kalau", "jika", "bila", "agar", "supaya",
    "untuk", "buat", "dari", "pada", "dalam", "dengan", "tanpa", "oleh", "tentang", "seperti",
    "adalah", "yaitu", "yakni", "ialah", "bukan", "tidak", "jangan", "belum", "sudah", "telah",
    "sedang", "akan", "masih", "pernah", "selalu", "sering", "kadang", "jarang", "hanya", "cuma",
    "saja", "juga", "pula", "lagi", "terus", "lalu", "kemudian", "setelah", "sebelum", "ketika",
    "saat", "waktu", "selama", "sampai", "hingga", "sejak", "bahwa", "sambil", "meski", "walau",
    "saya", "kamu", "anda", "kita", "kami", "mereka", "kalian", "beliau", "dirinya", "sendiri",
    "sini", "situ", "sana", "mana", "siapa", "kapan", "kenapa", "mengapa", "bagaimana", "berapa",
    "semua", "setiap", "banyak", "sedikit", "beberapa", "lain", "lainnya", "sama", "beda", "mirip",
    # Kata kerja & sifat sehari-hari
    "bisa", "dapat", "boleh", "harus", "wajib", "perlu", "butuh", "ingin", "mahu", "suka", "cinta",
    "tahu", "paham", "erti", "ingat", "lupa", "pikir", "rasa", "lihat", "tonton", "dengar", "bicara",
    "bilang", "kata", "ngomong", "tanya", "jawab", "tulis", "ketik", "baca", "hitung", "cari", "temu",
    "ambil", "kasih", "beri", "terima", "minta", "tolong", "bantu", "coba", "tes", "pakai", "guna",
    "bikin", "kerja", "main", "jalan", "lari", "duduk", "berdiri", "tidur", "bangun", "makan", "minum",
    "pergi", "datang", "pulang", "masuk", "keluar", "naik", "turun", "buka", "tutup", "mulai", "selesai",
    "berhenti", "tunggu", "lanjut", "ubah", "ganti", "hapus", "simpan", "kirim", "tarik", "dorong",
    "beli", "jual", "bayar", "sewa", "pinjam", "belajar", "ajar", "latih", "tunggu", "tahan", "lepas",
    "besar", "kecil", "tinggi", "rendah", "panjang", "pendek", "lebar", "sempit", "tebal", "tipis",
    "cepat", "lambat", "pelan", "keras", "lembut", "halus", "kasar", "berat", "ringan", "kuat", "lemah",
    "baru", "lama", "muda", "tua", "baik", "bagus", "keren", "hebat", "buruk", "jelek", "parah", "rusak",
    "benar", "betul", "salah", "keliru", "pasti", "jelas", "ragu", "aman", "bahaya", "mudah", "gampang",
    "sulit", "susah", "ribet", "murah", "mahal", "gratis", "penuh", "kosong", "ramai", "sepi", "hening",
    "sunyi", "bising", "terang", "gelap", "panas", "dingin", "hangat", "sejuk", "basah", "kering",
    "bersih", "kotor", "rapi", "cantik", "indah", "ganteng", "lucu", "aneh", "unik", "wajar", "biasa",
    "penting", "utama", "khusus", "umum", "resmi", "asli", "palsu", "lengkap", "kurang", "lebih",
    "sangat", "banget", "sekali", "agak", "cukup", "terlalu", "paling", "hampir", "kira", "mungkin",
    # Kata benda & waktu umum
    "orang", "manusia", "teman", "kawan", "sahabat", "keluarga", "ayah", "bapak", "ibu", "anak", "adik",
    "kakak", "rumah", "kamar", "kantor", "sekolah", "kampus", "toko", "pasar", "kota", "desa", "negara",
    "dunia", "bumi", "langit", "matahari", "bulan", "bintang", "air", "api", "angin", "tanah", "hujan",
    "pagi", "siang", "sore", "malam", "hari", "minggu", "tahun", "detik", "menit", "jam", "kemarin",
    "besok", "lusa", "sekarang", "nanti", "tadi", "dulu", "barusan", "awal", "tengah", "akhir", "ujung",
    "atas", "bawah", "depan", "belakang", "kiri", "kanan", "luar", "pinggir", "sekitar", "dekat", "jauh",
    "suara", "huruf", "kalimat", "paragraf", "teks", "tulisan", "bahasa", "nama", "judul", "cerita",
    "buku", "kertas", "gambar", "foto", "video", "musik", "lagu", "film", "berita", "pesan", "chat",
    "komputer", "laptop", "layar", "monitor", "keyboard", "mouse", "mikrofon", "speaker", "headset",
    "internet", "jaringan", "sinyal", "server", "aplikasi", "program", "sistem", "fitur", "tombol",
    "pengaturan", "aturan", "masalah", "solusi", "hasil", "proses", "bagian", "tempat", "barang", "alat",
    "harga", "uang", "duit", "nomor", "angka", "huruf", "warna", "merah", "biru", "hijau", "kuning",
    "hitam", "putih", "ungu", "jingga", "coklat", "selamat", "terima", "terimakasih", "maaf", "permisi",
    "halo", "hai", "oke", "baiklah", "mantap", "siap", "sabar", "tenang", "santuy", "santai",
    # Kata percakapan santai / slang Indonesia & imbuhan umum yang sering salah terpelajari oleh auto-learn
    "gak", "enggak", "nggak", "ngga", "ndak", "udah", "belom", "kalo", "karna", "emang", "memang",
    "cuman", "doang", "gimana", "ngapain", "bener", "pinter", "seger", "kek", "kayak", "kaya",
    "entah", "kali", "kain", "memuji", "puji", "baju", "celana", "sepatu", "topi", "kunci", "pintu", "meja",
    "kursi", "lampu", "jam", "buku", "pena", "tas", "dompet", "gelas", "piring", "sendok", "garpu",
    "satu", "dua", "tiga", "empat", "lima", "enam", "tujuh", "delapan", "sembilan", "sepuluh",
    "seratus", "seribu", "ribu", "juta", "puluh", "ratus", "cuy", "bro", "bang", "mbak", "guys", "gaes",
    "anjir", "wkwk", "haha", "hehe", "sip", "yuk", "ayo", "nih", "tuh", "yah", "mah", "wah",
    # Bahasa Inggris sehari-hari yang sering muncul di ucapan santai
    "about", "after", "again", "always", "because", "before", "better", "between", "bring", "build",
    "change", "check", "clean", "clear", "click", "close", "color", "could", "count", "create",
    "default", "delete", "device", "different", "enter", "error", "every", "example", "falling", "false", "first",
    "focus", "found", "frame", "front", "funny", "great", "group", "happy", "hello", "house", "image",
    "index", "input", "install", "issue", "later", "learn", "level", "light", "limit", "local", "logic",
    "magic", "maybe", "memory", "merge", "model", "money", "month", "morning", "mouse", "music", "never",
    "night", "noise", "normal", "nothing", "number", "office", "online", "order", "other", "output",
    "paper", "party", "patch", "pause", "people", "phone", "photo", "place", "plant", "player", "please",
    "point", "power", "press", "price", "print", "profile", "project", "prompt", "public", "quick",
    "quiet", "radio", "random", "ready", "really", "record", "render", "reply", "reset", "result",
    "return", "review", "right", "round", "scale", "scene", "score", "screen", "script", "search",
    "second", "select", "server", "setup", "share", "shift", "short", "should", "simple", "since",
    "single", "skill", "sleep", "small", "smart", "smooth", "sound", "space", "speak", "speed", "spell",
    "split", "stage", "stand", "start", "state", "still", "stone", "store", "story", "stream", "strong",
    "style", "super", "switch", "system", "table", "target", "thank", "thanks", "their", "there", "these",
    "thing", "think", "third", "those", "three", "throw", "timer", "title", "today", "toggle", "total",
    "touch", "track", "trade", "train", "trash", "trick", "trigger", "trust", "truth", "trying", "under",
    "update", "upload", "usage", "using", "usual", "value", "version", "video", "voice", "watch", "water",
    "where", "which", "while", "white", "whole", "window", "without", "world", "worry", "worse", "worst",
    "worth", "would", "write", "wrong", "young",
    # Hari, bulan, & kata bahasa Inggris/Indonesia umum yang kebetulan sama dengan nama karakter/senjata game
    "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday",
    "january", "february", "march", "april", "june", "july", "august", "september", "october", "november", "december",
    "operator", "chamber", "harbor", "lighter", "robin", "sparkle", "phantom", "breach", "viper", "encore",
    "blade", "banner", "wanderer", "sheriff", "phoenix", "deadlock", "spectre", "fracture", "radiant",
    "flawless", "thrifty", "defuse", "vengeance", "purify", "flicker", "retribution", "constellation",
    "convene", "echo", "rover", "ember", "horizon", "hush", "veto", "pelita", "fajar", "tiara", "biara",
    "juara", "muara", "segera", "saudara", "sementara", "tentara", "penjara", "menara", "wisata", "wanita",
    "jelita", "derita", "berani", "pulau", "kamera", "stater", "sirene", "sekret",
))

# Kata pendek/umum yang tidak boleh digabung menjadi bigram fuzzy
_NO_JOIN_WORDS = frozenset((
    "di", "ke", "ya", "ga", "gk", "tdk", "yg", "dg", "dan", "ini", "itu", "ada", "aja", "kok",
    "kan", "deh", "sih", "lah", "nah", "dong", "loh", "tau", "mau", "aku", "dia", "nya", "pun",
    "the", "and", "for", "are", "but", "not", "you", "all", "can", "had", "her", "was", "one",
    "our", "out", "has", "his", "how", "man", "new", "now", "old", "see", "two", "way", "who",
))

_TOKEN_SPLIT_RE = re.compile(r"([A-Za-z][A-Za-z0-9'\-]*|[^A-Za-z]+)")
_ALPHA_ONLY_RE = re.compile(r"[^a-z]")
_NON_SIMPLE_TERM_RE = re.compile(r"[^A-Za-z0-9'\-]")


def _phonetic_key(word, cadel=True):
    """Normalisasi fonetik bahasa Indonesia + cadel (R/L, F/V, C/S/Z, K/Q, Th/T, Ph/F) untuk fuzzy match."""
    s = _ALPHA_ONLY_RE.sub("", word.lower())
    if not s:
        return ""
    for src, dst in (
        ("ph", "f"), ("th", "t"), ("sh", "s"), ("ch", "c"), ("ck", "k"),
        ("qu", "k"), ("kh", "h"), ("gh", "g"), ("ae", "e"), ("oe", "u"),
        ("ie", "i"), ("ou", "u"), ("ey", "e"), ("ay", "ai"), ("oo", "u"),
    ):
        s = s.replace(src, dst)
    s = s.replace("v", "f").replace("z", "s").replace("q", "k").replace("x", "ks").replace("y", "i")
    if cadel:
        s = s.replace("l", "r")
    # Gabungkan huruf ganda berurutan (tt->t, ss->s, nn->n, rr->r)
    out = [s[0]]
    for ch in s[1:]:
        if ch != out[-1]:
            out.append(ch)
    return "".join(out)


def _first_char_group(ch, cadel=True):
    c = ch.lower()
    if c in ("c", "k", "q"):
        return "k"
    if c in ("f", "v", "p"):
        return "f"
    if c in ("s", "z", "x"):
        return "s"
    if cadel and c in ("r", "l"):
        return "r"
    if c in ("i", "y"):
        return "i"
    if c in ("u", "w"):
        return "u"
    if c in ("j", "g"):
        return "j"
    return c


def _levenshtein(a, b, max_dist=3):
    """Jarak edit Levenshtein cepat dengan early-exit jika melampaui max_dist."""
    if a == b:
        return 0
    la, lb = len(a), len(b)
    if abs(la - lb) > max_dist:
        return max_dist + 1
    if la > lb:
        a, b, la, lb = b, a, lb, la
    prev = list(range(la + 1))
    for j in range(1, lb + 1):
        bj = b[j - 1]
        cur = [j] + [0] * la
        row_min = j
        for i in range(1, la + 1):
            cost = 0 if a[i - 1] == bj else 1
            v = min(prev[i] + 1, cur[i - 1] + 1, prev[i - 1] + cost)
            cur[i] = v
            if v < row_min:
                row_min = v
        if row_min > max_dist:
            return max_dist + 1
        prev = cur
    return prev[la]


def _sim_ratio(a, b):
    m = max(len(a), len(b))
    if m == 0:
        return 1.0
    d = _levenshtein(a, b, max_dist=max(2, int(m * 0.40)))
    return max(0.0, 1.0 - d / m)


_FILLER_TERMS = frozenset(("dll", "dsb", "dst", "etc", "dan lain lain"))


def parse_custom_terms(raw):
    """Parse input teks custom (dipisahkan koma / titik koma / baris baru) menjadi list unik bersih.
    Aman terhadap teks copy-paste berformat 'Kategori (...): Nama1, Nama2, dll.'."""
    if not raw:
        return []
    if isinstance(raw, (list, tuple)):
        chunks = [str(x) for x in raw]
    else:
        chunks = re.split(r"[\n;]+", str(raw))
    seen = set()
    out = []
    for line in chunks:
        line = line.strip()
        if not line:
            continue
        # Jika baris punya header kategori seperti "Genshin Impact (Natlan 2026): Mavuika, Citlali" -> ambil bagian sesudah ':'
        # Jangan potong bila ':' ada di dalam daftar koma atau judul game tunggal ("Spider-Man: Miles Morales", "Cyberpunk 2077: Phantom Liberty")
        if ":" in line:
            head, tail = line.split(":", 1)
            if "," not in head and "," in tail and tail.strip() and (
                any(ch in head for ch in ("(", "&", "/", "–", "-"))
                or any(d.isdigit() for d in head)
                or len(head.split()) >= 3
            ):
                line = tail
        for part in line.split(","):
            it = part.strip().lstrip("-•* \t").rstrip(".,;: \t")
            if not it or len(it) < 2:
                continue
            lo = it.lower()
            if lo in _FILLER_TERMS or lo.startswith("dll"):
                continue
            if lo not in seen:
                seen.add(lo)
                out.append(it)
    return out


def valid_glossary_packs(packs):
    if not isinstance(packs, (list, tuple)):
        return list(DEFAULT_GLOSSARY_PACKS)
    valid = [p for p in packs if p in GAME_GLOSSARY_PACKS]
    return list(dict.fromkeys(valid))


class _CompiledGlossary:
    __slots__ = (
        "alias_pat", "alias_map", "exact_multi_pat", "exact_multi_map",
        "exact_canon", "single_entries", "by_pkey", "by_group", "hotwords_list", "llm_hint",
    )

    def __init__(self, packs, custom_terms, cadel):
        aliases = {}
        canon_all = []
        seen_c = set()

        # Custom user terms selalu diprioritaskan paling atas
        for term in custom_terms:
            lo = term.lower()
            if lo not in seen_c:
                seen_c.add(lo)
                canon_all.append(term)

        pack_labels = []
        for pk in packs:
            pdata = GAME_GLOSSARY_PACKS.get(pk)
            if not pdata:
                continue
            pack_labels.append(pdata["label"])
            for k, v in pdata.get("aliases", {}).items():
                aliases[k.lower()] = v
            for term in pdata.get("canon", ()):
                lo = term.lower()
                if lo not in seen_c:
                    seen_c.add(lo)
                    canon_all.append(term)

        # Regex alias eksak (urutan terpanjang dulu agar frasa 2-3 kata menang dari 1 kata)
        if aliases:
            keys = sorted(aliases.keys(), key=len, reverse=True)
            self.alias_pat = re.compile(
                r"(?<!\w)(?:" + "|".join(re.escape(k) for k in keys) + r")(?!\w)",
                flags=re.IGNORECASE,
            )
            self.alias_map = aliases
        else:
            self.alias_pat = None
            self.alias_map = {}

        # Peta kapitalisasi eksak untuk nama resmi (1 kata & multi-kata 2-3+ kata)
        self.exact_canon = {}
        exact_multi = {}
        self.single_entries = []
        self.by_pkey = {}
        self.by_group = {}
        for term in canon_all:
            raw_clean = _ALPHA_ONLY_RE.sub("", term.lower())
            if not raw_clean:
                continue
            lo_term = term.lower()
            # Kapitalisasi eksak hanya untuk nama yang punya huruf kapital & tidak bertabrakan dengan kata biasa
            if any(c.isupper() for c in term) and lo_term not in _PROTECTED_COMMON_WORDS:
                if " " in term or _NON_SIMPLE_TERM_RE.search(term):
                    exact_multi[lo_term] = term
                else:
                    self.exact_canon[lo_term] = term
            # Indeks fuzzy fonetik hanya untuk nama 1-kata tanpa spasi/angka (>= 5 huruf) agar "Helldivers 2" tidak jadi "Helldivers 2 2"
            if (
                " " not in term
                and not any(ch.isdigit() for ch in term)
                and len(raw_clean) >= 5
                and raw_clean not in _PROTECTED_COMMON_WORDS
                and lo_term not in _PROTECTED_COMMON_WORDS
            ):
                pk = _phonetic_key(raw_clean, cadel=cadel)
                if len(pk) >= 4:
                    entry = (term, raw_clean, pk)
                    self.single_entries.append(entry)
                    self.by_pkey.setdefault(pk, []).append(entry)
                    grp = _first_char_group(raw_clean[0], cadel=cadel)
                    self.by_group.setdefault(grp, []).append(entry)
        if exact_multi:
            mkeys = sorted(exact_multi.keys(), key=len, reverse=True)
            self.exact_multi_pat = re.compile(
                r"(?<!\w)(?:" + "|".join(re.escape(k) for k in mkeys) + r")(?!\w)",
                flags=re.IGNORECASE,
            )
            self.exact_multi_map = exact_multi
        else:
            self.exact_multi_pat = None
            self.exact_multi_map = {}

        # Hotwords terfokus (maks 55 istilah terbaik agar faster-whisper tetap tajam & tidak terdilusi)
        hw = []
        hw_seen = set()
        for t in custom_terms:
            if t.lower() not in hw_seen:
                hw_seen.add(t.lower())
                hw.append(t)
        # Ambil merata dari paket aktif (utamakan paket game spesifik dulu dibanding 'umum')
        ordered_packs = [p for p in packs if p != "umum"] + (["umum"] if "umum" in packs else [])
        if ordered_packs:
            per_pack = max(5, (55 - len(hw)) // max(1, len(ordered_packs)))
            for pk in ordered_packs:
                pdata = GAME_GLOSSARY_PACKS.get(pk)
                if not pdata:
                    continue
                added = 0
                for term in pdata.get("canon", ()):
                    lo = term.lower()
                    if lo not in hw_seen and len(term) >= 4:
                        hw_seen.add(lo)
                        hw.append(term)
                        added += 1
                        if added >= per_pack or len(hw) >= 55:
                            break
                if len(hw) >= 55:
                    break
        self.hotwords_list = hw[:55]

        # Konteks ringkas untuk LLM polish (4B/9B)
        if pack_labels or custom_terms:
            sample = ", ".join(self.hotwords_list[:40])
            self.llm_hint = (
                "Konteks Glosarium Game 2026 aktif ("
                + ", ".join(pack_labels[:6])
                + (f"; istilah khusus pengguna: {', '.join(custom_terms[:15])}" if custom_terms else "")
                + "). Pastikan ejaan nama karakter, lokasi, dan istilah game berikut ditulis persis benar "
                f"tanpa typo bila muncul sesuai konteks suara: {sample}."
            )
        else:
            self.llm_hint = ""

    def _best_fuzzy(self, raw_alpha, cadel):
        if len(raw_alpha) < 5 or raw_alpha in _PROTECTED_COMMON_WORDS:
            return None
        pk = _phonetic_key(raw_alpha, cadel=cadel)
        if len(pk) < 4:
            return None

        # 1. Exact phonetic skeleton match (sangat akurat untuk salah-dengar/cadel seperti mafuika->Mavuika, kaltetia->Cartethyia)
        exact_hits = self.by_pkey.get(pk)
        if exact_hits:
            best_term, best_score = None, 0.0
            for term, canon_raw, _ in exact_hits:
                if abs(len(raw_alpha) - len(canon_raw)) > 3:
                    continue
                sc = _sim_ratio(raw_alpha, canon_raw)
                if sc > best_score:
                    best_term, best_score = term, sc
            if best_term and best_score >= 0.62:
                return best_term

        # 2. High-similarity Levenshtein fallback dalam grup fonetik huruf awal yang sama
        grp = _first_char_group(raw_alpha[0], cadel=cadel)
        cands = self.by_group.get(grp)
        if not cands:
            return None
        best_term, best_score = None, 0.0
        for term, canon_raw, canon_pk in cands:
            max_len_diff = 3 if len(canon_raw) >= 9 else 2
            if abs(len(raw_alpha) - len(canon_raw)) > max_len_diff or abs(len(pk) - len(canon_pk)) > 2:
                continue
            p_sim = _sim_ratio(pk, canon_pk)
            if p_sim < 0.80:
                continue
            r_sim = _sim_ratio(raw_alpha, canon_raw)
            comb = 0.60 * p_sim + 0.40 * r_sim
            min_req = 0.86 if len(canon_raw) <= 6 else 0.78
            if comb >= min_req and (r_sim >= 0.65 or (p_sim >= 0.88 and r_sim >= 0.58)) and comb > best_score:
                best_term, best_score = term, comb
        return best_term

    def apply(self, text, fuzzy=True, cadel=True):
        if not text:
            return text
        # 1. Terapkan alias eksak salah-dengar & kapitalisasi nama resmi multi-kata / bertanda-baca (selalu aktif walau fuzzy=False)
        if self.alias_pat is not None:
            def _sub_alias(m):
                src = m.group(0)
                dst = self.alias_map.get(src.lower(), src)
                if dst.islower():
                    if len(src) > 1 and src.isupper():
                        return dst.upper()
                    if src[:1].isupper():
                        return dst[:1].upper() + dst[1:]
                return dst

            text = self.alias_pat.sub(_sub_alias, text)
        if self.exact_multi_pat is not None:
            text = self.exact_multi_pat.sub(lambda m: self.exact_multi_map.get(m.group(0).lower(), m.group(0)), text)

        parts = _TOKEN_SPLIT_RE.findall(text)
        if not parts:
            return text
        word_idxs = [i for i, p in enumerate(parts) if p and p[0].isalpha()]
        if not word_idxs:
            return text

        # 2. Cek gabung-2-kata (bigram) untuk nama yang terpecah Whisper (mis. "neu filet" -> "Neuvillette")
        used = set()
        if fuzzy and len(word_idxs) >= 2:
            for k in range(len(word_idxs) - 1):
                i1, i2 = word_idxs[k], word_idxs[k + 1]
                if i1 in used or i2 in used:
                    continue
                sep = "".join(parts[i1 + 1:i2])
                if sep != " ":
                    continue
                w1, w2 = parts[i1].lower(), parts[i2].lower()
                if w1 in _NO_JOIN_WORDS or w2 in _NO_JOIN_WORDS:
                    continue
                if w1 in _PROTECTED_COMMON_WORDS and w2 in _PROTECTED_COMMON_WORDS:
                    continue
                joined = _ALPHA_ONLY_RE.sub("", w1 + w2)
                if len(joined) >= 6:
                    # Hanya cocokkan bigram bila panjang gabungan dekat dengan nama target (hindari gabung sembarangan)
                    hit = self._best_fuzzy(joined, cadel=cadel)
                    if hit and len(_ALPHA_ONLY_RE.sub("", hit.lower())) >= 6:
                        # Pastikan skor gabungan sangat tinggi
                        if _sim_ratio(_phonetic_key(joined, cadel), _phonetic_key(hit, cadel)) >= 0.88:
                            parts[i1] = hit
                            parts[i1 + 1:i2 + 1] = [""] * (i2 - i1)
                            used.add(i1); used.add(i2)

        # 3. Cek token tunggal (exact capitalization + fuzzy fonetik, jaga akhiran posesif 's)
        for idx in word_idxs:
            if idx in used:
                continue
            tok = parts[idx]
            suffix = ""
            base_tok = tok
            if len(tok) > 3 and tok.lower().endswith("'s"):
                base_tok, suffix = tok[:-2], tok[-2:]
            lo = base_tok.lower()
            if lo in self.exact_canon:
                parts[idx] = self.exact_canon[lo] + suffix
                continue
            if not fuzzy or lo in _PROTECTED_COMMON_WORDS:
                continue
            raw_alpha = _ALPHA_ONLY_RE.sub("", lo)
            hit = self._best_fuzzy(raw_alpha, cadel=cadel)
            if hit:
                if hit.islower():
                    if len(base_tok) > 1 and base_tok.isupper():
                        hit = hit.upper()
                    elif base_tok[:1].isupper():
                        hit = hit[:1].upper() + hit[1:]
                parts[idx] = hit + suffix

        return "".join(parts)


_GLOSSARY_CACHE = (None, None)
_GLOSSARY_LOCK = threading.Lock()


def get_compiled_glossary(packs, custom_terms="", cadel=True):
    global _GLOSSARY_CACHE
    norm_packs = tuple(valid_glossary_packs(packs))
    norm_custom = tuple(parse_custom_terms(custom_terms))
    sig = (norm_packs, norm_custom, bool(cadel))
    snap = _GLOSSARY_CACHE
    if snap[0] == sig:
        return snap[1]
    with _GLOSSARY_LOCK:
        snap = _GLOSSARY_CACHE
        if snap[0] == sig:
            return snap[1]
        compiled = _CompiledGlossary(norm_packs, norm_custom, bool(cadel))
        _GLOSSARY_CACHE = (sig, compiled)
        return compiled


def apply_game_glossary(text, packs, custom_terms="", fuzzy=True, cadel=True):
    if not text:
        return text
    g = get_compiled_glossary(packs, custom_terms=custom_terms, cadel=cadel)
    return g.apply(text, fuzzy=fuzzy, cadel=cadel)


def get_glossary_hotwords(packs, custom_terms="", cadel=True, extra_words=None, max_words=60):
    """Gabungkan hotwords kamus pengguna + glosarium game aktif secara terfokus untuk faster-whisper."""
    g = get_compiled_glossary(packs, custom_terms=custom_terms, cadel=cadel)
    out = []
    seen = set()
    for w in (extra_words or ()):
        s = str(w or "").strip()
        if s and s.lower() not in seen:
            seen.add(s.lower())
            out.append(s)
    for w in g.hotwords_list:
        if len(out) >= max_words:
            break
        if w.lower() not in seen:
            seen.add(w.lower())
            out.append(w)
    return " ".join(out) if out else None


def get_glossary_llm_hint(packs, custom_terms="", cadel=True):
    g = get_compiled_glossary(packs, custom_terms=custom_terms, cadel=cadel)
    return g.llm_hint
