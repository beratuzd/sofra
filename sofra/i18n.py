"""Interface texts in five languages.

Each row of TABLE is: key | Türkçe | English | Deutsch | Français | Español
"""
from __future__ import annotations

import locale
import os
from datetime import date

LANGUAGES = {"tr": "Türkçe", "en": "English", "de": "Deutsch", "fr": "Français", "es": "Español"}

TABLE = """
nav.recipes | Tarifler | Recipes | Rezepte | Recettes | Recetas
nav.plan | Yemek planı | Meal plan | Essensplan | Repas prévus | Plan de comidas
nav.market | Market | Shopping | Einkauf | Courses | Compra
nav.settings | Ayarlar | Settings | Einstellungen | Réglages | Ajustes
nav.timer | Sayaç | Timer | Timer | Minuteur | Temporizador
save | Kaydet | Save | Speichern | Enregistrer | Guardar
cancel | Vazgeç | Cancel | Abbrechen | Annuler | Cancelar
close | Kapat | Close | Schließen | Fermer | Cerrar
delete | Sil | Delete | Löschen | Supprimer | Eliminar
edit | Düzenle | Edit | Bearbeiten | Modifier | Editar
add | Ekle | Add | Hinzufügen | Ajouter | Añadir
undo | Geri al | Undo | Rückgängig | Annuler | Deshacer
rename | Adını değiştir | Rename | Umbenennen | Renommer | Cambiar nombre
name | Ad | Name | Name | Nom | Nombre
back | Geri | Back | Zurück | Retour | Volver
none | Yok | None | Keine | Aucun | Ninguno
today | Bugün | Today | Heute | Aujourd'hui | Hoy
name.needed | Bir ad yaz. | Enter a name. | Bitte einen Namen eingeben. | Saisissez un nom. | Escribe un nombre.
saved.as | {name} kaydedildi | Saved to {name} | Gespeichert als {name} | Enregistré dans {name} | Guardado en {name}
min | {n} dk | {n} min | {n} Min. | {n} min | {n} min
hour | {n} sa | {n} hr | {n} Std. | {n} h | {n} h

recipes.new | Yeni tarif | New recipe | Neues Rezept | Nouvelle recette | Nueva receta
recipes.count | {n} tarif | Recipes: {n} | Rezepte: {n} | Recettes : {n} | Recetas: {n}
recipes.search | Tariflerde ara | Search recipes | Rezepte suchen | Chercher une recette | Buscar recetas
recipes.none | Aramana uyan tarif yok. | No recipe matches your search. | Kein Rezept passt zur Suche. | Aucune recette ne correspond. | Ninguna receta coincide.
recipes.empty | Henüz tarif yok. İlkini ekle. | No recipes yet. Add your first one. | Noch keine Rezepte. Lege das erste an. | Aucune recette. Ajoutez la première. | Aún no hay recetas. Añade la primera.
scope.all | Her yerde | Everywhere | Überall | Partout | En todo
scope.name | Adında | In the name | Im Namen | Dans le nom | En el nombre
scope.ingredients | Malzemelerde | In ingredients | In den Zutaten | Dans les ingrédients | En ingredientes
sort.name | Ada göre | By name | Nach Name | Par nom | Por nombre
sort.rating | Puana göre | By rating | Nach Bewertung | Par note | Por puntuación
sort.date | En yeni | Newest | Neueste | Plus récentes | Más recientes
sort.time | En hızlı | Quickest | Schnellste | Plus rapides | Más rápidas
rating.any | Her puan | Any rating | Jede Bewertung | Toutes les notes | Cualquier nota
rating.min | En az {n} yıldız | {n} stars or more | Ab {n} Sternen | {n} étoiles et plus | {n} estrellas o más
cat.all | Bütün tarifler | All recipes | Alle Rezepte | Toutes les recettes | Todas las recetas
cat.favorites | Favoriler | Favorites | Favoriten | Favoris | Favoritas
cat.title | Kategoriler | Categories | Kategorien | Catégories | Categorías
cat.manage | Kategorileri düzenle | Edit categories | Kategorien bearbeiten | Modifier les catégories | Editar categorías
cat.new | Yeni kategori | New category | Neue Kategorie | Nouvelle catégorie | Nueva categoría
cat.inside | Şunun içinde | Inside | Innerhalb von | Dans | Dentro de
cat.top | En üstte | At the top level | Oberste Ebene | Au premier niveau | En el nivel superior
cat.delete.ask | {name} silinsin mi? Tarifler silinmez. | Delete {name}? Its recipes stay. | {name} löschen? Die Rezepte bleiben. | Supprimer {name} ? Les recettes restent. | ¿Eliminar {name}? Las recetas se conservan.

servings | Porsiyon | Servings | Portionen | Portions | Porciones
servings.n | {n} porsiyon | Serves {n} | {n} Portionen | {n} portions | {n} porciones
prep | Hazırlık | Prep | Vorbereitung | Préparation | Preparación
cook.time | Pişirme | Cooking | Kochzeit | Cuisson | Cocción
total | Toplam | Total | Gesamt | Total | Total
difficulty | Zorluk | Difficulty | Schwierigkeit | Difficulté | Dificultad
difficulty.easy | Kolay | Easy | Einfach | Facile | Fácil
difficulty.medium | Orta | Medium | Mittel | Moyen | Media
difficulty.hard | Zor | Hard | Schwer | Difficile | Difícil
ingredients | Malzemeler | Ingredients | Zutaten | Ingrédients | Ingredientes
directions | Yapılışı | Directions | Zubereitung | Préparation | Elaboración
notes | Notlar | Notes | Notizen | Notes | Notas
nutrition | Besin değeri | Nutrition | Nährwerte | Valeurs nutritives | Información nutricional
description | Kısa açıklama | Short description | Kurzbeschreibung | Description courte | Descripción breve
source | Kaynak | Source | Quelle | Source | Fuente
link | Bağlantı | Link | Link | Lien | Enlace
link.open | Sayfayı aç | Open page | Seite öffnen | Ouvrir la page | Abrir página
link.bad | Bağlantı http:// ya da https:// ile başlamalı. | A link must start with http:// or https://. | Ein Link muss mit http:// oder https:// beginnen. | Un lien doit commencer par http:// ou https://. | Un enlace debe empezar por http:// o https://.
rating | Puan | Rating | Bewertung | Note | Puntuación
photo | Fotoğraf | Photo | Foto | Photo | Foto
photo.choose | Fotoğraf seç | Choose photo | Foto wählen | Choisir une photo | Elegir foto
photo.remove | Fotoğrafı kaldır | Remove photo | Foto entfernen | Retirer la photo | Quitar foto
photo.bad | Bu dosya resim olarak açılamadı. | This file could not be opened as a picture. | Diese Datei ließ sich nicht als Bild öffnen. | Ce fichier n'a pas pu être ouvert comme image. | No se pudo abrir este archivo como imagen.
edit.title | Tarifi düzenle | Edit recipe | Rezept bearbeiten | Modifier la recette | Editar receta
edit.ingredients.hint | Her satıra bir malzeme. Başlık için satırı : ile bitir. | One ingredient per line. End a line with : for a heading. | Eine Zutat pro Zeile. Überschriften enden mit : | Un ingrédient par ligne. Terminez par : pour un titre. | Un ingrediente por línea. Termina con : para un título.
edit.directions.hint | Her satıra bir adım. | One step per line. | Ein Schritt pro Zeile. | Une étape par ligne. | Un paso por línea.
edit.discard | Değişiklikler kaydedilmedi. Yine de kapatılsın mı? | Your changes are not saved. Close anyway? | Die Änderungen sind nicht gespeichert. Trotzdem schließen? | Vos modifications ne sont pas enregistrées. Fermer quand même ? | Los cambios no se han guardado. ¿Cerrar de todos modos?
edit.keep | Düzenlemeye dön | Keep editing | Weiter bearbeiten | Continuer | Seguir editando
edit.drop | Kaydetmeden kapat | Close without saving | Ohne Speichern schließen | Fermer sans enregistrer | Cerrar sin guardar
view.cook | Pişirmeye başla | Start cooking | Kochen starten | Cuisiner | Empezar a cocinar
view.plan | Plana ekle | Add to plan | Zum Plan hinzufügen | Ajouter au menu | Añadir al plan
view.shop | Listeye ekle | Add to list | Auf die Liste | Ajouter à la liste | Añadir a la lista
view.shop.n | {n} malzemeyi listeye ekle | Add {n} to the list | {n} auf die Liste setzen | Ajouter {n} à la liste | Añadir {n} a la lista
view.favorite | Favorilere ekle | Add to favorites | Zu Favoriten | Ajouter aux favoris | Añadir a favoritas
view.unfavorite | Favorilerden çıkar | Remove from favorites | Aus Favoriten entfernen | Retirer des favoris | Quitar de favoritas
view.pin | Başa sabitle | Pin to top | Oben anheften | Épingler en haut | Fijar arriba
view.unpin | Sabitlemeyi kaldır | Unpin | Nicht mehr anheften | Ne plus épingler | No fijar
view.note | Not ekle | Add note | Notiz hinzufügen | Ajouter une note | Añadir nota
view.delete.ask | {name} silinsin mi? Bu geri alınamaz. | Delete {name}? This cannot be undone. | {name} löschen? Das lässt sich nicht rückgängig machen. | Supprimer {name} ? C'est définitif. | ¿Eliminar {name}? No se puede deshacer.
units.own | Tarifteki ölçüler | As written | Wie im Rezept | Comme écrit | Como está escrito
units.metric | Metrik | Metric | Metrisch | Métrique | Métrico
units.us | ABD ölçüleri | US units | US-Maße | Unités US | Unidades de EE. UU.
no.ingredients | Malzeme yazılmamış. | No ingredients written. | Keine Zutaten angegeben. | Aucun ingrédient indiqué. | No hay ingredientes escritos.
no.directions | Yapılışı yazılmamış. | No directions written. | Keine Zubereitung angegeben. | Aucune préparation indiquée. | No hay elaboración escrita.

cook.step | Adım {n} / {all} | Step {n} of {all} | Schritt {n} von {all} | Étape {n} sur {all} | Paso {n} de {all}
cook.next | Sonraki adım | Next step | Nächster Schritt | Étape suivante | Siguiente paso
cook.previous | Önceki | Previous | Zurück | Précédente | Anterior
cook.finish | Bitir | Finish | Fertig | Terminer | Terminar
cook.one | Adım adım | Step by step | Schritt für Schritt | Étape par étape | Paso a paso
cook.whole | Bütün adımlar | All steps | Alle Schritte | Toutes les étapes | Todos los pasos
cook.timer | {time} sayaç başlat | Start {time} timer | Timer {time} starten | Lancer {time} | Iniciar {time}
cook.done | Afiyet olsun! | Enjoy your meal! | Guten Appetit! | Bon appétit ! | ¡Buen provecho!
cook.keys | İleri ve geri için ok tuşlarını kullan. | Use the arrow keys to move between steps. | Mit den Pfeiltasten blätterst du weiter. | Utilisez les flèches pour changer d'étape. | Usa las flechas para cambiar de paso.
timer.new | Yeni sayaç | New timer | Neuer Timer | Nouveau minuteur | Nuevo temporizador
timer.minutes | Dakika | Minutes | Minuten | Minutes | Minutos
timer.start | Başlat | Start | Starten | Démarrer | Iniciar
timer.pause | Duraklat | Pause | Pause | Pause | Pausar
timer.resume | Sürdür | Resume | Weiter | Reprendre | Reanudar
timer.more | +1 dk | +1 min | +1 Min. | +1 min | +1 min
timer.over | {name}: süre doldu | {name}: time is up | {name}: Zeit abgelaufen | {name} : c'est l'heure | {name}: se acabó el tiempo
timer.bad | 1 ile 1440 arasında bir sayı yaz. | Enter a number from 1 to 1440. | Gib eine Zahl von 1 bis 1440 ein. | Saisissez un nombre de 1 à 1440. | Escribe un número del 1 al 1440.

slot.breakfast | Kahvaltı | Breakfast | Frühstück | Petit-déjeuner | Desayuno
slot.lunch | Öğle | Lunch | Mittagessen | Déjeuner | Almuerzo
slot.dinner | Akşam | Dinner | Abendessen | Dîner | Cena
slot.snack | Ara öğün | Snack | Snack | En-cas | Merienda
plan.week | Hafta | Week | Woche | Semaine | Semana
plan.month | Ay | Month | Monat | Mois | Mes
plan.add | Yemek ekle | Add meal | Mahlzeit hinzufügen | Ajouter un repas | Añadir comida
plan.meal | Öğün | Meal | Mahlzeit | Repas | Comida
plan.day | Gün | Day | Tag | Jour | Día
plan.what | Tarif ya da yemek adı | Recipe or dish name | Rezept oder Gericht | Recette ou plat | Receta o plato
plan.shop | Haftayı listeye ekle | Shop for this week | Woche auf die Liste | Courses de la semaine | Comprar para la semana
plan.shop.none | Bu haftanın planında malzemesi olan tarif yok. | No recipe with ingredients is planned this week. | Diese Woche ist kein Rezept mit Zutaten geplant. | Aucune recette avec ingrédients cette semaine. | No hay recetas con ingredientes esta semana.
plan.export | Takvime aktar | Export to calendar | In Kalender exportieren | Exporter l'agenda | Exportar al calendario
plan.menus | Menüler | Menus | Menüs | Menus | Menús
plan.open | Tarifi aç | Open recipe | Rezept öffnen | Ouvrir la recette | Abrir receta
plan.remove | Plandan çıkar | Remove from plan | Aus dem Plan entfernen | Retirer du menu | Quitar del plan
plan.more | +{n} daha | +{n} more | +{n} weitere | +{n} autres | +{n} más
plan.hint | Yemeği başka bir güne sürükleyebilirsin. | Drag a meal to move it to another day. | Ziehe eine Mahlzeit auf einen anderen Tag. | Glissez un repas vers un autre jour. | Arrastra una comida a otro día.
plan.added | {name} plana eklendi | {name} added to the plan | {name} wurde eingeplant | {name} ajouté au menu | {name} añadido al plan
menu.none | Kayıtlı menü yok. Güzel bir haftayı menü olarak sakla, sonra istediğin tarihe koy. | No menus yet. Save a good week as a menu and reuse it on any date. | Noch keine Menüs. Speichere eine gute Woche und nutze sie an jedem Datum. | Aucun menu. Enregistrez une bonne semaine pour la réutiliser. | Aún no hay menús. Guarda una buena semana y reutilízala.
menu.save | Bu haftayı menü yap | Save this week as a menu | Woche als Menü speichern | Enregistrer cette semaine | Guardar esta semana
menu.use | Bu haftaya koy | Use in this week | In diese Woche einsetzen | Utiliser cette semaine | Usar en esta semana
menu.empty | Bu haftanın planı boş. | This week's plan is empty. | Der Plan dieser Woche ist leer. | Le menu de cette semaine est vide. | El plan de esta semana está vacío.
menu.count | {n} yemek | Dishes: {n} | Gerichte: {n} | Plats : {n} | Platos: {n}
menu.day | {n}. gün | Day {n} | Tag {n} | Jour {n} | Día {n}

shop.lists | Listeler | Lists | Listen | Listes | Listas
shop.new | Yeni liste | New list | Neue Liste | Nouvelle liste | Nueva lista
shop.first | Market listesi | Shopping list | Einkaufsliste | Liste de courses | Lista de la compra
shop.add | 2 kg domates | 2 kg tomatoes | 2 kg Tomaten | 2 kg de tomates | 2 kg de tomates
shop.by.aisle | Reyona göre | By aisle | Nach Abteilung | Par rayon | Por pasillo
shop.by.recipe | Tarife göre | By recipe | Nach Rezept | Par recette | Por receta
shop.left | {n} kaldı | {n} left | Noch {n} | Reste {n} | Quedan {n}
shop.alldone | Hepsi alındı | All bought | Alles gekauft | Tout est acheté | Todo comprado
shop.clear | Alınanları sil | Remove bought items | Gekauftes entfernen | Retirer les achats faits | Quitar lo comprado
shop.copy | Metin olarak kopyala | Copy as text | Als Text kopieren | Copier le texte | Copiar como texto
shop.copied | Liste kopyalandı | List copied | Liste kopiert | Liste copiée | Lista copiada
shop.empty | Liste boş. Yukarıdan ekle ya da bir tariften gönder. | The list is empty. Add something above or send a recipe here. | Die Liste ist leer. Füge oben etwas hinzu oder sende ein Rezept. | La liste est vide. Ajoutez un article ou envoyez une recette. | La lista está vacía. Añade algo arriba o envía una receta.
shop.amount | Miktar | Amount | Menge | Quantité | Cantidad
shop.aisle | Reyon | Aisle | Abteilung | Rayon | Pasillo
shop.other | Kendi eklediklerin | Added by you | Selbst hinzugefügt | Ajoutés par vous | Añadidos por ti
shop.added | {n} malzeme listeye eklendi | {n} added to the list | {n} auf die Liste gesetzt | {n} ajoutés à la liste | {n} añadidos a la lista
shop.delete.ask | {name} listesi silinsin mi? | Delete the list {name}? | Liste {name} löschen? | Supprimer la liste {name} ? | ¿Eliminar la lista {name}?
aisle.produce | Manav | Fruit and vegetables | Obst und Gemüse | Fruits et légumes | Frutas y verduras
aisle.meat | Et ve balık | Meat and fish | Fleisch und Fisch | Viande et poisson | Carne y pescado
aisle.dairy | Süt ve yumurta | Dairy and eggs | Milch und Eier | Crèmerie et œufs | Lácteos y huevos
aisle.bakery | Fırın | Bakery | Bäckerei | Boulangerie | Panadería
aisle.pantry | Kuru gıda | Dry goods | Vorräte | Épicerie | Despensa
aisle.spices | Baharat | Spices | Gewürze | Épices | Especias
aisle.frozen | Donuk | Frozen | Tiefkühl | Surgelés | Congelados
aisle.drinks | İçecek | Drinks | Getränke | Boissons | Bebidas
aisle.household | Temizlik ve ev | Household | Haushalt | Maison | Hogar
aisle.other | Diğer | Other | Sonstiges | Autres | Otros

set.language | Dil | Language | Sprache | Langue | Idioma
set.theme | Görünüm | Appearance | Darstellung | Apparence | Apariencia
theme.light | Açık | Light | Hell | Clair | Claro
theme.dark | Koyu | Dark | Dunkel | Sombre | Oscuro
theme.system | Bilgisayarla aynı | Same as computer | Wie das System | Comme l'ordinateur | Igual que el equipo
set.units | Ölçüler | Units | Maßeinheiten | Unités | Unidades
set.data | Verilerin | Your data | Deine Daten | Vos données | Tus datos
set.data.where | Her şey bu bilgisayarda, şu klasörde: | Everything stays on this computer, in: | Alles bleibt auf diesem Computer, in: | Tout reste sur cet ordinateur, dans : | Todo se queda en este equipo, en:
set.backup | Yedek al | Back up | Sichern | Sauvegarder | Hacer copia
set.restore | Yedekten geri yükle | Restore a backup | Sicherung einspielen | Restaurer | Restaurar copia
set.restore.ask | Şu anki tariflerin, planın ve listelerin yedektekilerle değişecek. | Your current recipes, plan and lists will be replaced by the backup. | Rezepte, Plan und Listen werden durch die Sicherung ersetzt. | Vos recettes, menus et listes seront remplacés par la sauvegarde. | Tus recetas, plan y listas se sustituirán por la copia.
set.restore.done | Yedek geri yüklendi | Backup restored | Sicherung eingespielt | Sauvegarde restaurée | Copia restaurada
set.restore.bad | Bu dosya bir Sofra yedeği değil. Hiçbir şey değişmedi. | This file is not a Sofra backup. Nothing was changed. | Diese Datei ist keine Sofra-Sicherung. Nichts wurde geändert. | Ce fichier n'est pas une sauvegarde Sofra. Rien n'a changé. | Este archivo no es una copia de Sofra. No se cambió nada.
data.recovered | Veri dosyası bozuktu. Bir önceki kayıt açıldı. | The data file was damaged. The previous save was opened. | Die Datendatei war beschädigt. Der vorige Stand wurde geöffnet. | Le fichier était endommagé. La version précédente a été ouverte. | El archivo estaba dañado. Se abrió la versión anterior.
error | Bir şey ters gitti: {text} | Something went wrong: {text} | Etwas ist schiefgelaufen: {text} | Un problème est survenu : {text} | Algo salió mal: {text}

unit.tsp | çay kaşığı | tsp | TL | c. à c. | cdta
unit.tbsp | yemek kaşığı | tbsp | EL | c. à s. | cda
unit.dessertspoon | tatlı kaşığı | dessertspoon | Dessertlöffel | c. à dessert | cda de postre
unit.cup | cup | cup | Cup | tasse | taza
unit.glass | su bardağı | glass | Glas | verre | vaso
unit.teaglass | çay bardağı | tea glass | Teeglas | verre à thé | vaso de té
unit.floz | fl oz | fl oz | fl oz | fl oz | fl oz
unit.clove | diş | cloves | Zehen | gousses | dientes
unit.bunch | demet | bunch | Bund | bouquet | manojo
unit.pinch | tutam | pinch | Prise | pincée | pizca
unit.piece | adet | pcs | Stück | pièces | uds.
unit.can | kutu | can | Dose | boîte | lata
unit.pack | paket | pack | Packung | paquet | paquete
unit.slice | dilim | slices | Scheiben | tranches | rebanadas

months | Ocak,Şubat,Mart,Nisan,Mayıs,Haziran,Temmuz,Ağustos,Eylül,Ekim,Kasım,Aralık | January,February,March,April,May,June,July,August,September,October,November,December | Januar,Februar,März,April,Mai,Juni,Juli,August,September,Oktober,November,Dezember | janvier,février,mars,avril,mai,juin,juillet,août,septembre,octobre,novembre,décembre | enero,febrero,marzo,abril,mayo,junio,julio,agosto,septiembre,octubre,noviembre,diciembre
days | Pazartesi,Salı,Çarşamba,Perşembe,Cuma,Cumartesi,Pazar | Monday,Tuesday,Wednesday,Thursday,Friday,Saturday,Sunday | Montag,Dienstag,Mittwoch,Donnerstag,Freitag,Samstag,Sonntag | lundi,mardi,mercredi,jeudi,vendredi,samedi,dimanche | lunes,martes,miércoles,jueves,viernes,sábado,domingo
"""


def _read() -> dict[str, dict[str, str]]:
    texts: dict[str, dict[str, str]] = {code: {} for code in LANGUAGES}
    for row in TABLE.splitlines():
        if row.strip():
            key, *cells = (cell.strip() for cell in row.split(" | "))
            for code, cell in zip(LANGUAGES, cells, strict=True):
                texts[code][key] = cell
    return texts


TEXTS = _read()
language = "en"


def use(code: str) -> None:
    global language
    language = code if code in LANGUAGES else "en"


def computer_language() -> str:
    code = ""
    try:
        code = locale.getlocale()[0] or ""
        if os.name == "nt":
            import ctypes
            code = locale.windows_locale.get(ctypes.windll.kernel32.GetUserDefaultUILanguage(), code)
    except (ValueError, OSError, AttributeError):
        pass
    code = (code or os.environ.get("LANG", ""))[:2].lower()
    return {"tu": "tr"}.get(code, code) if {"tu": "tr"}.get(code, code) in LANGUAGES else "en"


def t(key: str, **values) -> str:
    text = TEXTS[language][key]
    return text.format(**values) if values else text


def unit_name(unit: str) -> str:
    return TEXTS[language].get(f"unit.{unit}", unit)


def comma() -> bool:
    """Every language here except English writes 1,5."""
    return language != "en"


def capital(text: str) -> str:
    first = {"i": "İ"}.get(text[:1], text[:1].upper()) if language == "tr" else text[:1].upper()
    return first + text[1:]


def month_name(day: date) -> str:
    return capital(t("months").split(",")[day.month - 1])


def day_name(day: date, short: bool = False) -> str:
    name = capital(t("days").split(",")[day.weekday()])
    return (name[:3] if language != "de" else name[:2]) if short else name


def long_date(day: date) -> str:
    month = t("months").split(",")[day.month - 1]
    if language == "en":
        return f"{day_name(day)}, {month} {day.day}"
    if language == "de":
        return f"{day_name(day)}, {day.day}. {month}"
    if language == "es":
        return f"{day_name(day)}, {day.day} de {month}"
    if language == "fr":
        return f"{day_name(day)} {day.day} {month}"
    return f"{day.day} {month} {day_name(day)}"


def span(first: date, last: date) -> str:
    """'28 Aralık – 3 Ocak'"""
    def part(day: date) -> str:
        month = t("months").split(",")[day.month - 1]
        return f"{month} {day.day}" if language == "en" else f"{day.day}{'.' if language == 'de' else ''} {month}"
    return f"{part(first)} – {part(last)}"


def duration(minutes: int) -> str:
    hours, rest = divmod(minutes, 60)
    return " ".join(filter(None, [t("hour", n=hours) if hours else "", t("min", n=rest) if rest else ""]))
