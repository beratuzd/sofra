"""One table of common foods, used for nutrition, dates, shelves, prices and allergies.

Columns: key | tr | en | de | fr | es | kcal protein carbs fat (per 100 g) | grams per piece, grams per ml,
grams in the smallest usual pack (0: sold by weight) | place, days it keeps, rough price in lira per kg | allergens
The first name in each language is the one shown. Values are rounded and meant as a guide.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from . import amounts
from .text import words

PLACES = ("fridge.vegetables", "fridge.fruit", "fridge.dairy", "fridge.meat", "fridge.door", "freezer",
          "cupboard.grains", "cupboard.legumes", "cupboard.baking", "cupboard.oils", "cupboard.spices",
          "cupboard.snacks", "cupboard.other")
_PLACE = {"veg": 0, "fruit": 1, "dairy": 2, "meat": 3, "door": 4, "ice": 5, "grain": 6, "bean": 7, "bake": 8,
          "oil": 9, "spice": 10, "snack": 11, "other": 12}

TABLE = """
tomato | domates | tomato,tomatoes | Tomate,tomaten | tomate,tomates | tomate,tomates | 18 0.9 3.9 0.2 | 120 .6 0 | veg 7 55 |
cherry_tomato | çeri domates | cherry tomato,cherry tomatoes | Kirschtomate,kirschtomaten | tomate cerise,tomates cerises | tomate cherry,tomates cherry | 18 0.9 3.9 0.2 | 15 .6 0 | veg 7 90 |
onion | soğan,kuru soğan,kırmızı soğan | onion,onions,shallot,shallots | Zwiebel,zwiebeln | oignon,oignons,échalote | cebolla,cebollas | 40 1.1 9.3 0.1 | 130 .6 0 | veg 30 25 |
spring_onion | taze soğan,yeşil soğan | spring onion,spring onions,scallion,scallions,green onion,green onions | Frühlingszwiebel,frühlingszwiebeln | ciboule | cebolleta,cebolletas | 32 1.8 7.3 0.2 | 15 .3 0 | veg 6 80 |
garlic | sarımsak | garlic | Knoblauch | ail | ajo | 149 6.4 33 0.5 | 40 .6 0 | veg 60 220 |
potato | patates | potato,potatoes | Kartoffel,kartoffeln | pomme de terre,pommes de terre | patata,patatas,papa | 77 2 17 0.1 | 170 .65 0 | veg 30 30 |
carrot | havuç | carrot,carrots | Karotte,karotten,möhre,möhren | carotte,carottes | zanahoria,zanahorias | 41 0.9 9.6 0.2 | 75 .55 0 | veg 21 35 |
pepper | biber,yeşil biber,sivri biber,dolmalık biber,kapya biber,kapya | pepper,peppers,bell pepper,bell peppers,green pepper,green peppers | Paprika,paprikaschote,paprikaschoten | poivron,poivrons | pimiento,pimientos | 26 1 6 0.3 | 90 .5 0 | veg 8 70 |
eggplant | patlıcan | eggplant,aubergine,eggplants,aubergines | Aubergine,auberginen | aubergine,aubergines | berenjena,berenjenas | 25 1 6 0.2 | 250 .35 0 | veg 7 50 |
zucchini | kabak,sakız kabağı | zucchini,courgette,courgettes | Zucchini | courgette,courgettes | calabacín,calabacines | 17 1.2 3.1 0.3 | 200 .5 0 | veg 7 45 |
cucumber | salatalık,hıyar | cucumber,cucumbers | Gurke,gurken | concombre,concombres | pepino,pepinos | 15 0.7 3.6 0.1 | 130 .5 0 | veg 7 45 |
lettuce | marul,kıvırcık,roka | lettuce,arugula,rocket | Salat,kopfsalat,rucola | laitue,salade,roquette | lechuga,rúcula | 15 1.4 2.9 0.2 | 350 .15 0 | veg 5 60 |
spinach | ıspanak,semizotu | spinach | Spinat | épinard,épinards | espinaca,espinacas | 23 2.9 3.6 0.4 | 30 .13 0 | veg 4 60 |
parsley | maydanoz,dereotu,nane,taze nane | parsley,dill,mint,cilantro,coriander | Petersilie,dill,minze | persil,aneth,menthe | perejil,eneldo,menta,cilantro | 36 3 6.3 0.8 | 2 .1 0 | veg 5 200 |
leek | pırasa | leek,leeks | Lauch,porree | poireau,poireaux | puerro,puerros | 61 1.5 14 0.3 | 150 .4 0 | veg 10 45 |
cabbage | lahana | cabbage | Kohl,weißkohl | chou | col,repollo | 25 1.3 5.8 0.1 | 1200 .4 0 | veg 21 25 |
broccoli | brokoli,karnabahar | broccoli,cauliflower | Brokkoli,blumenkohl | brocoli,chou-fleur | brócoli,coliflor | 34 2.8 6.6 0.4 | 500 .35 0 | veg 6 60 |
mushroom | mantar | mushroom,mushrooms | Champignon,champignons,pilze | champignon,champignons | champiñón,champiñones,setas | 22 3.1 3.3 0.3 | 18 .3 0 | veg 5 130 |
celery | kereviz | celery,celeriac | Sellerie | céleri | apio | 16 0.7 3 0.2 | 300 .45 0 | veg 14 45 |
beet | pancar | beet,beets,beetroot | Rote Bete | betterave,betteraves | remolacha | 43 1.6 9.6 0.2 | 150 .6 0 | veg 21 40 |
pumpkin | balkabağı,bal kabağı | pumpkin,butternut squash | Kürbis | potiron,citrouille,courge | calabaza | 26 1 6.5 0.1 | 2000 .5 0 | veg 14 40 |
green_beans | taze fasulye,yeşil fasulye | green beans,green bean | Grüne Bohnen | haricots verts | judías verdes | 31 1.8 7 0.2 | 6 .45 0 | veg 6 110 |
peas | bezelye | peas | Erbsen | petits pois | guisantes | 81 5.4 14 0.4 | 1 .6 0 | veg 5 110 |
okra | bamya | okra | Okra | gombo,gombos | okra | 33 1.9 7.5 0.2 | 10 .4 0 | veg 4 250 |
avocado | avokado | avocado,avocados | Avocado,avocados | avocat,avocats | aguacate,aguacates | 160 2 8.5 15 | 170 .6 0 | fruit 5 160 |
ginger | zencefil,taze zencefil | ginger | Ingwer | gingembre | jengibre | 80 1.8 18 0.8 | 30 .5 0 | veg 21 250 |
corn | mısır | corn,sweetcorn | Mais | maïs | maíz | 86 3.3 19 1.4 | 150 .65 0 | veg 5 60 |
lemon | limon,misket limonu,lime | lemon,lemons,lime,limes | Zitrone,zitronen,limette | citron,citrons | limón,limones,lima | 29 1.1 9.3 0.3 | 90 1 0 | fruit 21 50 |
apple | elma | apple,apples | Apfel,äpfel | pomme,pommes | manzana,manzanas | 52 0.3 14 0.2 | 180 .5 0 | fruit 30 45 |
banana | muz | banana,bananas | Banane,bananen | banane,bananes | plátano,plátanos,banana | 89 1.1 23 0.3 | 120 .6 0 | fruit 5 90 |
orange | portakal,mandalina | orange,oranges,tangerine,mandarin | Orange,orangen,mandarine | orange,oranges,mandarine | naranja,naranjas,mandarina | 47 0.9 12 0.1 | 160 .6 0 | fruit 14 45 |
strawberry | çilek | strawberry,strawberries | Erdbeere,erdbeeren | fraise,fraises | fresa,fresas | 32 0.7 7.7 0.3 | 12 .6 0 | fruit 3 120 |
grape | üzüm | grape,grapes | Traube,trauben | raisin frais,raisins frais | uva,uvas | 69 0.7 18 0.2 | 5 .6 0 | fruit 6 80 |
stone_fruit | şeftali,kayısı,erik,kiraz | peach,peaches,apricot,plum,cherries | Pfirsich,aprikose,pflaume,kirschen | pêche,abricot,prune,cerises | melocotón,albaricoque,ciruela,cerezas | 42 0.9 10 0.2 | 110 .6 0 | fruit 5 90 |
pear | armut | pear,pears | Birne,birnen | poire,poires | pera,peras | 57 0.4 15 0.1 | 170 .6 0 | fruit 10 70 |
melon | karpuz,kavun | watermelon,melon | Wassermelone,melone | pastèque,melon | sandía,melón | 32 0.7 8 0.2 | 3000 .6 0 | fruit 7 25 |
milk | süt | milk | Milch | lait | leche | 61 3.2 4.8 3.3 | 1000 1.03 1000 | dairy 5 48 | dairy
yogurt | yoğurt,süzme yoğurt,labne | yogurt,yoghurt,greek yogurt | Joghurt | yaourt,yogourt | yogur | 61 3.5 4.7 3.3 | 125 1.03 500 | dairy 14 75 | dairy
ayran | ayran,kefir | ayran,kefir,buttermilk | Ayran,kefir,buttermilch | ayran,kéfir | ayran,kéfir | 38 1.9 3 2 | 250 1.02 1000 | dairy 10 45 | dairy
butter | tereyağı,tereyağ,margarin | butter | Butter | beurre | mantequilla | 717 0.9 0.1 81 | 250 .95 250 | dairy 45 520 | dairy
cream | krema,kaymak,sıvı krema | cream,heavy cream,sour cream,double cream | Sahne,schlagsahne,schmand | crème,crème fraîche | nata,crema | 292 2.2 3.5 30 | 200 1 200 | dairy 7 280 | dairy
cheese | peynir,kaşar,kaşar peyniri,beyaz peynir,lor,tulum | cheese,cheddar,mozzarella,feta,parmesan,cream cheese,ricotta | Käse,frischkäse,feta | fromage | queso | 330 22 2 26 | 30 .5 250 | dairy 14 420 | dairy
egg | yumurta | egg,eggs | Ei,eier | œuf,œufs,oeuf,oeufs | huevo,huevos | 143 13 0.7 9.5 | 55 1 550 | dairy 28 130 | eggs
beef | dana eti,et,kuşbaşı,dana,sığır eti,biftek | beef,steak,stewing beef,veal | Rindfleisch,rind,steak | bœuf,boeuf,veau | ternera,carne de res,res | 217 26 0 12 | 200 .9 0 | meat 3 850 |
mince | kıyma,dana kıyma | ground beef,minced beef,mince,minced meat,ground meat | Hackfleisch | viande hachée,bœuf haché | carne picada | 250 18 0 20 | 200 .9 0 | meat 2 720 |
lamb | kuzu,kuzu eti | lamb | Lamm,lammfleisch | agneau | cordero | 282 17 0 23 | 200 .9 0 | meat 3 950 |
chicken | tavuk,tavuk göğsü,tavuk but,piliç,hindi | chicken,chicken breast,chicken thighs,chicken legs,turkey | Hähnchen,huhn,hähnchenbrust,pute | poulet,dinde | pollo,pavo | 190 20 0 12 | 200 .9 0 | meat 2 230 |
sausage | sucuk,sosis,salam,pastırma,jambon | sausage,sausages,salami,ham,bacon,chorizo | Wurst,würstchen,salami,schinken,speck | saucisse,jambon,lard,lardons | salchicha,jamón,chorizo,beicon | 330 16 3 28 | 40 .7 200 | meat 21 650 |
fish | balık,levrek,çipura,somon,hamsi,uskumru | fish,salmon,cod,sea bass,trout,mackerel | Fisch,lachs,kabeljau,forelle | poisson,saumon,cabillaud,truite | pescado,salmón,bacalao,trucha | 180 20 0 11 | 180 .9 0 | meat 2 550 | fish
tuna | ton balığı,ton | tuna,canned tuna | Thunfisch | thon | atún | 130 26 0 3 | 160 .9 160 | cupboard 900 700 | fish
shrimp | karides,midye,kalamar | shrimp,prawns,prawn,mussels,squid,crab | Garnelen,muscheln,tintenfisch | crevettes,moules,calamars | gambas,camarones,mejillones,calamares | 99 21 1 1.2 | 12 .7 0 | meat 2 900 | shellfish
tofu | tofu,soya | tofu,soy,soya | Tofu,soja | tofu,soja | tofu,soja | 90 9.5 2.3 5 | 200 .9 200 | dairy 14 500 | soy
bread | ekmek,bazlama,simit,pide,bayat ekmek | bread,bun,buns,pita,baguette,toast | Brot,brötchen,baguette | pain,baguette | pan,panecillo | 265 9 49 3.2 | 40 .3 250 | grain 4 60 | gluten
wrap | lavaş,yufka,tortilla | tortilla,tortillas,phyllo,filo,wrap | Tortilla,filoteig,yufkateig | tortilla,pâte filo | tortilla,masa filo | 300 8 52 6 | 60 .4 350 | grain 10 130 | gluten
breadcrumbs | galeta unu | breadcrumbs,bread crumbs,panko | Semmelbrösel,paniermehl | chapelure | pan rallado | 395 13 72 5.3 | 25 .45 250 | bake 180 110 | gluten
flour | un,buğday unu,tam buğday unu | flour,all-purpose flour,wheat flour | Mehl,weizenmehl | farine | harina | 364 10 76 1 | 120 .55 1000 | bake 240 38 | gluten
corn_flour | mısır unu,pirinç unu | corn flour,cornmeal,rice flour,polenta | Maismehl,reismehl,polenta | farine de maïs,farine de riz,polenta | harina de maíz,harina de arroz | 365 7 77 2.5 | 120 .6 500 | bake 240 90 |
starch | nişasta,mısır nişastası,buğday nişastası | cornstarch,starch,corn starch | Speisestärke,stärke | maïzena,fécule | maicena,almidón | 381 0.3 91 0.1 | 8 .55 200 | bake 540 180 |
semolina | irmik | semolina | Grieß | semoule | sémola | 360 13 73 1.1 | 170 .7 500 | grain 300 60 | gluten
pasta | makarna,erişte,şehriye,spagetti,mantı | pasta,spaghetti,noodles,macaroni,penne,orzo | Nudeln,pasta,spaghetti | pâtes,spaghettis,nouilles | pasta,espaguetis,fideos | 371 13 75 1.5 | 100 .45 500 | grain 700 55 | gluten
rice | pirinç,pilavlık pirinç | rice,risotto rice | Reis | riz | arroz | 365 7 80 0.7 | 60 .85 1000 | grain 540 95 |
bulgur | bulgur,ince bulgur | bulgur,couscous | Bulgur,couscous | boulgour,couscous | bulgur,cuscús | 342 12 76 1.3 | 60 .75 1000 | grain 360 50 | gluten
oats | yulaf,yulaf ezmesi | oats,oatmeal,rolled oats | Haferflocken | flocons d'avoine,avoine | avena,copos de avena | 389 17 66 7 | 40 .38 500 | grain 240 90 | gluten
lentils | mercimek,kırmızı mercimek,yeşil mercimek | lentils,red lentils,green lentils,lentil | Linsen,rote linsen | lentilles,lentilles corail | lentejas,lentejas rojas | 352 25 60 1.1 | 1 .8 1000 | bean 540 75 |
chickpeas | nohut | chickpeas,chickpea | Kichererbsen | pois chiches | garbanzos | 364 19 61 6 | 1 .8 1000 | bean 540 90 |
beans | kuru fasulye,barbunya,fasulye | beans,kidney beans,white beans,black beans | Bohnen,kidneybohnen,weiße bohnen | haricots,haricots rouges,haricots blancs | alubias,frijoles,judías | 333 23 60 0.8 | 1 .8 1000 | bean 540 110 |
tomato_paste | salça,domates salçası,biber salçası | tomato paste,tomato puree | Tomatenmark | concentré de tomate | concentrado de tomate | 82 4.3 19 0.5 | 16 1.1 700 | door 60 110 |
canned_tomato | konserve domates,domates sosu,domates püresi | canned tomatoes,crushed tomatoes,tomato sauce,diced tomatoes,passata | Dosentomaten,passierte tomaten,tomatensauce | tomates concassées,sauce tomate,coulis de tomate | tomate triturado,salsa de tomate | 32 1.6 7 0.3 | 400 1.03 400 | cupboard 600 70 |
olive_oil | zeytinyağı,zeytin yağı | olive oil | Olivenöl | huile d'olive | aceite de oliva | 884 0 0 100 | 1000 .91 1000 | oil 540 420 |
oil | sıvı yağ,ayçiçek yağı,yağ | oil,vegetable oil,sunflower oil,canola oil | Öl,sonnenblumenöl,rapsöl | huile,huile de tournesol | aceite,aceite de girasol | 884 0 0 100 | 1000 .92 1000 | oil 540 110 |
vinegar | sirke,elma sirkesi | vinegar | Essig | vinaigre | vinagre | 18 0 0.6 0 | 500 1 500 | oil 1000 60 |
soy_sauce | soya sosu | soy sauce | Sojasauce,sojasoße | sauce soja | salsa de soja | 53 8 5 0.6 | 150 1.15 150 | door 365 300 | soy,gluten
ketchup | ketçap,hardal,acı sos | ketchup,mustard,hot sauce | Ketchup,senf | ketchup,moutarde | kétchup,mostaza | 101 1.5 25 0.5 | 400 1.1 400 | door 180 150 |
mayonnaise | mayonez | mayonnaise,mayo | Mayonnaise | mayonnaise | mayonesa | 680 1 1 75 | 350 .95 350 | door 90 220 | eggs
stock | et suyu,tavuk suyu,sebze suyu,bulyon | stock,chicken stock,beef stock,vegetable stock,broth,chicken broth | Brühe,hühnerbrühe,gemüsebrühe | bouillon,fond de volaille | caldo,caldo de pollo | 7 0.8 0.6 0.2 | 10 1 60 | cupboard 400 600 |
sugar | şeker,toz şeker,esmer şeker,pudra şekeri | sugar,brown sugar,powdered sugar,icing sugar | Zucker,puderzucker | sucre,cassonade | azúcar | 387 0 100 0 | 5 .85 1000 | bake 900 45 |
honey | bal,pekmez | honey,molasses,maple syrup | Honig,ahornsirup | miel,sirop d'érable | miel,sirope de arce | 304 0.3 82 0 | 450 1.42 450 | snack 700 400 |
jam | reçel,marmelat | jam,marmalade | Marmelade,konfitüre | confiture | mermelada | 278 0.4 69 0.1 | 380 1.3 380 | snack 300 180 |
cocoa | kakao | cocoa,cocoa powder | Kakao | cacao | cacao | 228 20 58 14 | 5 .45 100 | bake 500 600 |
chocolate | çikolata,bitter çikolata,damla çikolata | chocolate,dark chocolate,chocolate chips | Schokolade | chocolat | chocolate | 546 4.9 61 31 | 80 .65 80 | snack 300 700 | dairy
yeast | maya,kuru maya,yaş maya | yeast,dry yeast | Hefe,trockenhefe | levure de boulanger,levure | levadura | 325 40 41 7.6 | 10 .7 10 | bake 300 900 |
baking_powder | kabartma tozu,karbonat | baking powder,baking soda | Backpulver,natron | levure chimique,bicarbonate de soude | polvo de hornear,bicarbonato | 53 0 28 0 | 10 .9 50 | bake 500 400 |
vanilla | vanilya | vanilla,vanilla extract | Vanille,vanillezucker | vanille | vainilla | 288 0.1 13 0.1 | 5 .88 25 | bake 600 900 |
tahini | tahin,susam | tahini,sesame,sesame seeds,sesame oil | Tahini,sesam | tahini,sésame | tahini,sésamo | 595 17 21 54 | 300 1.05 300 | oil 300 350 | sesame
nuts | ceviz,badem,fındık,antep fıstığı,kaju,çam fıstığı | walnuts,walnut,almonds,almond,hazelnuts,hazelnut,pistachios,cashews,pine nuts,pecans,nuts | Walnüsse,mandeln,haselnüsse,pistazien,nüsse | noix,amandes,noisettes,pistaches | nueces,almendras,avellanas,pistachos | 620 17 18 56 | 3 .55 100 | snack 180 800 | nuts
peanut | yer fıstığı,fıstık ezmesi | peanuts,peanut,peanut butter | Erdnüsse,erdnussbutter | cacahuètes,beurre de cacahuète | cacahuetes,mantequilla de cacahuete | 580 25 18 49 | 1 .8 200 | snack 200 350 | peanuts
raisins | kuru üzüm,kuru kayısı,hurma,kuru incir | raisins,dried apricots,dates,dried figs | Rosinen,datteln | raisins secs,abricots secs,dattes | pasas,orejones,dátiles | 290 3 77 0.4 | 7 .65 200 | snack 300 350 |
olives | zeytin,siyah zeytin,yeşil zeytin | olives,black olives,green olives | Oliven | olives | aceitunas | 145 1 3.8 15 | 4 .6 400 | door 60 300 |
pickles | turşu | pickles,pickle | Essiggurken | cornichons | pepinillos | 12 0.5 2.4 0.2 | 40 .6 500 | door 120 110 |
frozen | dondurma,donuk sebze | ice cream,frozen vegetables | Eis,tiefkühlgemüse | glace,légumes surgelés | helado,verduras congeladas | 120 3 18 5 | 70 .6 450 | ice 180 200 |
salt | tuz | salt | Salz | sel | sal | 0 0 0 0 | 5 1.2 750 | spice 3000 25 |
black_pepper | karabiber,kara biber | black pepper,white pepper,ground pepper | Schwarzer Pfeffer,pfeffer | poivre | pimienta negra,pimienta | 251 10 64 3.3 | 2 .5 50 | spice 700 900 |
chili | pul biber,kırmızı biber,toz biber,kırmızı toz biber | chili flakes,red pepper flakes,paprika,chili powder,cayenne | Chiliflocken,paprikapulver,chilipulver | piment,paprika,piment en poudre | guindilla,pimentón | 282 14 54 14 | 2 .5 60 | spice 500 700 |
spices | kimyon,kekik,sumak,tarçın,zerdeçal,defne yaprağı,köri,kuru nane | cumin,thyme,oregano,cinnamon,turmeric,bay leaf,bay leaves,curry powder,nutmeg,basil,rosemary | Kreuzkümmel,thymian,oregano,zimt,kurkuma,lorbeerblatt,basilikum | cumin,thym,origan,cannelle,curcuma,laurier,basilic | comino,tomillo,orégano,canela,cúrcuma,laurel,albahaca | 300 11 60 10 | 1 .45 50 | spice 700 800 |
water | su,sıcak su,ılık su | water,hot water,warm water,cold water | Wasser | eau | agua | 0 0 0 0 | 250 1 1500 | other 365 8 |
soda | maden suyu,kola,gazoz,meyve suyu,portakal suyu | sparkling water,cola,juice,orange juice | Mineralwasser,cola,saft,orangensaft | eau gazeuse,jus,jus d'orange | agua con gas,refresco,zumo | 42 0.2 10 0 | 330 1.03 1000 | door 120 45 |
coffee | kahve,çay,türk kahvesi | coffee,tea | Kaffee,tee | café,thé | café,té | 5 0.2 0.8 0 | 2 .4 100 | other 400 600 |
""".replace("cupboard 900", "other 900").replace("cupboard 600", "other 600").replace("cupboard 400", "other 400")

LANGUAGES = ("tr", "en", "de", "fr", "es")


@dataclass(frozen=True)
class Food:
    key: str
    names: dict  # language -> name to show
    kcal: float
    protein: float
    carbs: float
    fat: float
    piece: float
    density: float
    pack: float
    place: str
    days: int
    price: float
    allergens: tuple

    def name(self, language: str) -> str:
        return self.names[language if language in self.names else "en"]


FOODS: dict[str, Food] = {}
_BY_WORDS: dict[tuple, str] = {}
for _row in TABLE.strip().splitlines():
    _key, *_names, _facts, _sizes, _rest, _allergens = (c.strip() for c in _row.split("|"))
    _place, _days, _price = _rest.split()
    FOODS[_key] = Food(_key, {code: cell.split(",")[0] for code, cell in zip(LANGUAGES, _names, strict=True)},
                       *map(float, _facts.split()), *map(float, _sizes.split()), PLACES[_PLACE[_place]], int(_days),
                       float(_price), tuple(filter(None, _allergens.split(","))))
    for _cell in _names:
        for _alias in _cell.split(","):
            _BY_WORDS.setdefault(tuple(words(_alias)), _key)
_LONGEST = max(map(len, _BY_WORDS))
# names with a food in them that are something else: the food they are, or nothing when the table does not have it
_OTHER = {tuple(words(_name)): _key for _key, _cell in {
    "vinegar": "apple cider vinegar,cider vinegar,rice vinegar,wine vinegar,red wine vinegar,white wine vinegar,malt vinegar",
    "oil": "coconut oil,peanut oil,groundnut oil,corn oil,rapeseed oil,sesame oil,sesame seed oil,walnut oil,chilli oil,"
           "susam yağı,mısır yağı,fındık yağı",
    "flour": "bread flour,plain flour,self raising flour,wholemeal flour",
    "starch": "potato starch,corn starch,tapioca starch,patates nişastası",
    "pasta": "egg noodles,egg noodle,rice noodles,rice noodle,rice vermicelli,glass noodles,pirinç eriştesi",
    "ketchup": "tomato ketchup,chilli sauce",
    "beans": "butter beans,cannellini beans",
    "tomato_paste": "red pepper paste,pepper paste,tomato passata",
    "pepper": "banana pepper,banana peppers",
    "sugar": "vanilla sugar,palm sugar,coconut sugar",
    "": "coconut milk,coconut cream,almond milk,oat milk,rice milk,rice wine,rice paper,rice paper sheets,fish sauce,"
        "fish stock,oyster sauce,sweet potato,sweet potatoes,ginger beer,cocoa butter,almond extract,lemon grass,"
        "vine leaves,grape leaves,hindistan cevizi sütü,badem sütü,yulaf sütü,balık sosu,istiridye sosu,tatlı patates",
}.items() for _name in _cell.split(",")}
_LONGEST_NAME = max(_LONGEST, *map(len, _OTHER))
# endings that leave a name the same food: domates-i, sogan-lar, onion-s
_ENDINGS = sorted(("s es i u si su yi yu in un nin nun lar ler lari leri larin lerin n en e er").split(), key=len,
                  reverse=True)


def _stems(word: str) -> list[str]:
    return [word, *(word[:-len(e)] for e in _ENDINGS if word.endswith(e) and len(word) - len(e) >= 4)]


@lru_cache(maxsize=2000)
def find(name: str) -> Food | None:
    """The food an ingredient names. Longer names win: 'domates salçası' is paste, not a tomato."""
    parts = words(amounts.bare_name(name))
    for size in range(min(_LONGEST_NAME, len(parts)), 0, -1):
        for start in range(len(parts) - size + 1):
            *head, last = parts[start:start + size]
            for stem in _stems(last):
                if (*head, stem) in _OTHER:
                    return FOODS.get(_OTHER[(*head, stem)])
                key = _BY_WORDS.get((*head, stem))
                if key:
                    return FOODS[key]
    return None


def is_exactly(name: str) -> bool:
    """Whether the table has this very name, rather than a food within it."""
    return tuple(words(amounts.bare_name(name))) in _BY_WORDS


def identity(name: str) -> str:
    """Equal for the same thing in any language: a food key, or else the plain name."""
    food = find(name)
    return food.key if food else " ".join(words(amounts.bare_name(name)))


def grams(line: amounts.Line, food: Food | None = None) -> float | None:
    """The weight of an ingredient line; None when the amount or the food is not known."""
    food = food or find(line.name)
    if line.low is None:
        return None
    amount = float(line.high or line.low)
    kind, size = amounts.UNITS.get(line.unit, ("count", 1))
    if kind == "mass":
        return amount * size
    if kind == "volume":
        return amount * size * (food.density if food else 1)
    if kind == "clove":
        return amount * 5
    if kind == "pinch":
        return amount * .5
    if not food:
        return None
    if kind == "bunch":
        return amount * (60 if food.piece < 20 else food.piece)
    if kind in ("can", "pack"):
        return amount * (food.pack or 400)
    if kind == "slice":
        return amount * min(food.piece, 30)
    return amount * food.piece
