"""Recipes for the first run, so the shelves are not empty. Written for this app."""
from .model import Category, Recipe
from .store import Store

_CATEGORIES = {
    "tr": ("Çorbalar", "Ana yemekler", "Etli", "Sebzeli", "Kahvaltı", "Tatlılar", "Salatalar"),
    "en": ("Soups", "Mains", "Meat", "Vegetable", "Breakfast", "Desserts", "Salads"),
    "de": ("Suppen", "Hauptgerichte", "Mit Fleisch", "Gemüse", "Frühstück", "Desserts", "Salate"),
    "fr": ("Soupes", "Plats", "Viande", "Légumes", "Petit-déjeuner", "Desserts", "Salades"),
    "es": ("Sopas", "Platos principales", "Carne", "Verduras", "Desayuno", "Postres", "Ensaladas"),
}
_TR = [
    dict(name="Süzme mercimek çorbası", cats=[0], prep="10 dk", cook="30 dk", servings=4, difficulty="easy",
         rating=5, favorite=True, pinned=True, description="Limonla açılan, kaşık kaşık içilen klasik.",
         ingredients="1,5 su bardağı kırmızı mercimek\n1 adet soğan\n1 adet havuç\n1 adet patates\n"
                     "2 yemek kaşığı zeytinyağı\n1 çay kaşığı kimyon\n1,5 l su\n1 tatlı kaşığı tuz\n\nÜzeri için:\n"
                     "2 yemek kaşığı tereyağı\n1 tatlı kaşığı pul biber\n1 adet limon",
         directions="Soğanı, havucu ve patatesi iri doğra.\nZeytinyağında soğanı 5 dakika çevir, sonra havuç ve "
                    "patatesi ekle.\nYıkanmış mercimeği, suyu ve kimyonu ekle. Kaynayınca altını kıs ve 25 dakika "
                    "pişir.\nÇorbayı pürüzsüz olana kadar blenderdan geçir, tuzunu ayarla.\nTereyağını erit, pul "
                    "biberi 30 saniye kavurup çorbanın üstüne gezdir. Limonla servis et."),
    dict(name="Menemen", cats=[4], prep="5 dk", cook="15 dk", servings=2, difficulty="easy", rating=4,
         description="Soğanlı mı soğansız mı, karar senin.",
         ingredients="4 adet yumurta\n3 adet domates\n3 adet yeşil biber\n2 yemek kaşığı tereyağı\n1 tutam tuz\n"
                     "1 tutam karabiber",
         directions="Biberleri ince doğra ve tereyağında 4 dakika kavur.\nDomatesleri küp küp ekle, suyunu çekene "
                    "kadar 8 dakika pişir.\nYumurtaları kır, tuz ve karabiber serp. Hafifçe karıştırarak 2-3 dakika "
                    "pişir.\nSulu kıvamdayken ocaktan al ve sıcak ekmekle getir."),
    dict(name="Fırında tavuk ve patates", cats=[1, 2], prep="20 dk", cook="1 saat", servings=4, difficulty="medium",
         rating=5, favorite=True, description="Tek tepsi, az bulaşık.",
         ingredients="1 kg tavuk but\n5 adet patates\n2 adet soğan\n4 diş sarımsak\n3 yemek kaşığı zeytinyağı\n"
                     "1 yemek kaşığı domates salçası\n2 yemek kaşığı yoğurt\n1 tatlı kaşığı kekik\n1 tatlı kaşığı tuz",
         directions="Yoğurt, salça, zeytinyağı, ezilmiş sarımsak, kekik ve tuzu karıştır.\nTavukları bu sosla "
                    "ovup 15 dakika dinlendir.\nPatates ve soğanı elma dilimi doğra, tepsiye yay, tavukları üstüne "
                    "diz.\n200°C fırında 60 dakika pişir, yarısında tepsiyi çevir.\nFırından çıkınca 5 dakika "
                    "beklet, sonra servis et."),
    dict(name="Zeytinyağlı taze fasulye", cats=[1, 3], prep="20 dk", cook="45 dk", servings=6, difficulty="easy",
         rating=4, description="Ertesi gün daha da güzel.",
         ingredients="750 g taze fasulye\n1 adet soğan\n3 adet domates\n0,5 su bardağı zeytinyağı\n"
                     "1 tatlı kaşığı toz şeker\n1 tatlı kaşığı tuz\n1 su bardağı su",
         directions="Fasulyeleri ayıkla ve uzunlamasına böl.\nSoğanı zeytinyağında 5 dakika yumuşat.\nFasulyeyi, "
                    "rendelenmiş domatesi, şekeri, tuzu ve suyu ekle.\nKapağı kapalı, kısık ateşte 40 dakika pişir."
                    "\nTenceresinde soğut, ılık ya da soğuk servis et."),
    dict(name="Fırın sütlaç", cats=[5], prep="10 dk", cook="50 dk", servings=6, difficulty="medium", rating=5,
         description="Üstü nar gibi kızarmış.",
         ingredients="1 l süt\n0,5 su bardağı pirinç\n1 su bardağı su\n0,75 su bardağı toz şeker\n"
                     "2 yemek kaşığı nişasta\n1 adet yumurta\n1 paket vanilya",
         directions="Pirinci suyla 15 dakika haşla.\nSütü ekle ve kaynayana kadar karıştır, 10 dakika kısık ateşte "
                    "tut.\nNişastayı yumurta ve biraz sütle aç, tencereye ince ince akıt. Şekeri ekleyip 5 dakika "
                    "daha pişir.\nVanilyayı kat, güveç kaplarına paylaştır.\nTepsiye su koy ve 220°C ızgarada üstü "
                    "kızarana kadar 15 dakika tut."),
    dict(name="Çoban salata", cats=[6], prep="15 dk", servings=4, difficulty="easy", rating=3,
         description="Domates mevsimindeyken.",
         ingredients="4 adet domates\n2 adet salatalık\n2 adet yeşil biber\n1 adet kırmızı soğan\n"
                     "0,5 demet maydanoz\n3 yemek kaşığı zeytinyağı\n1 adet limon\n1 çay kaşığı tuz",
         directions="Bütün sebzeleri küçük küpler hâlinde doğra.\nMaydanozu ince kıy ve ekle.\nZeytinyağı, limon "
                    "suyu ve tuzu çırpıp servisten hemen önce gezdir."),
]
_EN = [
    dict(name="Red lentil soup", cats=[0], prep="10 min", cook="30 min", servings=4, difficulty="easy", rating=5,
         favorite=True, pinned=True, description="Bright with lemon, thick enough to hold a spoon.",
         ingredients="300 g red lentils\n1 onion\n1 carrot\n1 potato\n2 tbsp olive oil\n1 tsp cumin\n1.5 l water\n"
                     "1 tsp salt\n\nTo finish:\n2 tbsp butter\n1 tsp chili flakes\n1 lemon",
         directions="Chop the onion, carrot and potato roughly.\nSoften the onion in the oil for 5 minutes, then add "
                    "the carrot and potato.\nAdd the rinsed lentils, water and cumin. Once it boils, turn the heat "
                    "down and cook for 25 minutes.\nBlend until smooth and season with the salt.\nMelt the butter, "
                    "sizzle the chili for 30 seconds and pour it over. Serve with lemon."),
    dict(name="Tomato and pepper eggs", cats=[4], prep="5 min", cook="15 min", servings=2, difficulty="easy",
         rating=4, description="Menemen, the Turkish breakfast pan.",
         ingredients="4 eggs\n3 tomatoes\n3 green peppers\n2 tbsp butter\n1 pinch salt\n1 pinch black pepper",
         directions="Slice the peppers and fry them in the butter for 4 minutes.\nAdd the diced tomatoes and cook "
                    "for 8 minutes until thick.\nCrack in the eggs, season, and stir gently for 2-3 minutes.\nTake "
                    "it off while still loose and serve with warm bread."),
    dict(name="Tray-roast chicken and potatoes", cats=[1, 2], prep="20 min", cook="1 hr", servings=4,
         difficulty="medium", rating=5, favorite=True, description="One tray, little washing up.",
         ingredients="1 kg chicken legs\n5 potatoes\n2 onions\n4 cloves garlic\n3 tbsp olive oil\n"
                     "1 tbsp tomato paste\n2 tbsp yoghurt\n1 tsp thyme\n1 tsp salt",
         directions="Mix the yoghurt, tomato paste, oil, crushed garlic, thyme and salt.\nRub it into the chicken "
                    "and leave for 15 minutes.\nCut the potatoes and onions into wedges, spread them on a tray and "
                    "set the chicken on top.\nRoast at 200°C for 60 minutes, turning the tray halfway.\nRest for 5 "
                    "minutes before serving."),
    dict(name="Green beans in olive oil", cats=[1, 3], prep="20 min", cook="45 min", servings=6, difficulty="easy",
         rating=4, description="Even better the next day.",
         ingredients="750 g green beans\n1 onion\n3 tomatoes\n120 ml olive oil\n1 tsp sugar\n1 tsp salt\n200 ml water",
         directions="Trim the beans and split them lengthways.\nSoften the onion in the oil for 5 minutes.\nAdd the "
                    "beans, grated tomato, sugar, salt and water.\nCover and cook over low heat for 40 minutes.\n"
                    "Cool in the pot and serve warm or cold."),
    dict(name="Baked rice pudding", cats=[5], prep="10 min", cook="50 min", servings=6, difficulty="medium",
         rating=5, description="With a well-browned top.",
         ingredients="1 l milk\n100 g rice\n200 ml water\n150 g sugar\n2 tbsp starch\n1 egg\n1 tsp vanilla",
         directions="Boil the rice in the water for 15 minutes.\nAdd the milk, bring to the boil while stirring, "
                    "then simmer for 10 minutes.\nWhisk the starch with the egg and a little milk and pour it in "
                    "slowly. Add the sugar and cook for 5 minutes.\nStir in the vanilla and divide between "
                    "ovenproof bowls.\nStand them in water and grill at 220°C for 15 minutes until browned."),
    dict(name="Shepherd's salad", cats=[6], prep="15 min", servings=4, difficulty="easy", rating=3,
         description="For when tomatoes are in season.",
         ingredients="4 tomatoes\n2 cucumbers\n2 green peppers\n1 red onion\n0.5 bunch parsley\n3 tbsp olive oil\n"
                     "1 lemon\n1 tsp salt",
         directions="Cut all the vegetables into small cubes.\nChop the parsley finely and add it.\nWhisk the oil, "
                    "lemon juice and salt and pour over just before serving."),
]


def fill(store: Store, language: str) -> None:
    names = _CATEGORIES.get(language, _CATEGORIES["en"])
    made = [Category(name) for name in names]
    made[2].parent = made[3].parent = made[1].id
    store.categories = {c.id: c for c in made}
    for row in _TR if language == "tr" else _EN:
        row = dict(row)
        recipe = Recipe(**{k: v for k, v in row.items() if k != "cats"},
                        categories=[made[n].id for n in row["cats"]])
        store.recipes[recipe.id] = recipe
    store.save()
