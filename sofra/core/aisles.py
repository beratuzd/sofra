"""Which shelf of the shop something is on. Keywords are Turkish and English."""
from .text import fold, words

AISLES = ("produce", "meat", "dairy", "bakery", "pantry", "spices", "frozen", "drinks", "household", "other")

_KEYWORDS = {
    "produce": "domates biber patlican sogan sarimsak patates havuc kabak salatalik marul roka maydanoz dereotu "
               "nane ispanak pirasa lahana brokoli karnabahar mantar kereviz pancar turp bezelye avokado limon "
               "elma armut muz portakal mandalina cilek uzum karpuz kavun seftali kayisi erik incir nar kiraz "
               "zencefil enginar bamya semizotu tomato tomatoes pepper peppers eggplant aubergine onion onions "
               "garlic potato potatoes carrot carrots zucchini cucumber lettuce arugula parsley dill mint spinach "
               "leek leeks cabbage broccoli cauliflower mushroom mushrooms celery beet radish avocado lemon lemons "
               "lime apple apples pear banana bananas orange strawberry strawberries grape peach apricot plum fig "
               "ginger basil cilantro coriander scallion scallions shallot",
    "meat": "et kiyma kusbasi tavuk hindi dana kuzu sucuk sosis salam pastirma balik somon levrek cipura hamsi "
            "karides ton beef chicken turkey lamb pork bacon ham sausage fish salmon tuna shrimp cod mince",
    "dairy": "sut yogurt peynir kasar tereyagi krema kaymak labne ayran yumurta lor milk yoghurt cheese butter "
             "cream egg eggs parmesan mozzarella feta cheddar",
    "bakery": "ekmek simit pide lavas yufka bazlama bread bun buns tortilla baguette pita phyllo",
    "pantry": "un seker pirinc bulgur makarna mercimek nohut fasulye salca zeytinyagi aycicek yag sirke bal pekmez "
              "recel tahin ceviz findik badem fistik kakao cikolata maya nisasta irmik sehriye eriste zeytin tursu "
              "flour sugar rice pasta spaghetti lentil lentils chickpea chickpeas beans bean oil vinegar honey jam "
              "walnut walnuts almond almonds hazelnut peanut cocoa chocolate yeast starch semolina noodles oats "
              "olives soy mustard ketchup mayonnaise stock broth vanilla raisins",
    "spices": "tuz karabiber pulbiber kimyon kekik sumak tarcin zerdecal kirmizibiber defne salt cumin thyme oregano "
              "paprika cinnamon turmeric rosemary nutmeg cloves chili",
    "frozen": "dondurulmus donmus dondurma frozen ice",
    "drinks": "su soda kola gazoz kahve cay water juice coffee tea cola wine beer",
    "household": "deterjan sabun sampuan pecete kagit havlu poset folyo sunger bulasik detergent soap shampoo "
                 "napkins towel towels foil sponge",
}
_PHRASES = {  # whole expressions beat single words
    "pantry": ("domates salcasi", "biber salcasi", "tavuk suyu", "et suyu", "fistik ezmesi", "kabartma tozu",
               "toz seker", "pudra sekeri", "tomato paste", "chicken stock", "chicken broth", "vegetable stock",
               "beef stock", "peanut butter", "baking powder", "baking soda", "coconut milk", "canned tomatoes",
               "crushed tomatoes", "olive oil", "zeytin yagi"),
    "spices": ("kirmizi biber", "pul biber", "toz biber", "kara biber", "black pepper", "red pepper flakes",
               "white pepper", "chili powder", "bay leaf"),
    "dairy": ("cream cheese", "sour cream"),
    "drinks": ("meyve suyu", "portakal suyu", "orange juice", "maden suyu"),
    "household": ("bulasik deterjani", "tuvalet kagidi", "kagit havlu", "toilet paper", "paper towel"),
    "bakery": ("galeta unu", "breadcrumbs", "bread crumbs"),
}
_WORD_TO_AISLE = {word: aisle for aisle, text in _KEYWORDS.items() for word in text.split()}


def find_aisle(name: str) -> str:
    text = " ".join(words(name))
    for aisle, phrases in _PHRASES.items():
        if any(fold(p) in text for p in phrases):
            return aisle
    parts = text.split()
    for word in parts:
        if word in _WORD_TO_AISLE:
            return _WORD_TO_AISLE[word]
    for word in parts:  # "domatesi", "sogani": a known word with a Turkish ending
        for size in range(len(word) - 1, 3, -1):
            if word[:size] in _WORD_TO_AISLE:
                return _WORD_TO_AISLE[word[:size]]
    return "other"
