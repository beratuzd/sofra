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

nav.kitchen | Dolap | Pantry | Vorrat | Provisions | Despensa
nav.budget | Bütçe | Budget | Budget | Budget | Presupuesto
nav.food | Beslenme | Nutrition | Ernährung | Nutrition | Nutrición
place.fridge | Buzdolabı | Fridge | Kühlschrank | Réfrigérateur | Nevera
place.cupboard | Kiler | Cupboard | Schrank | Placard | Armario
place.fridge.vegetables | Sebzelik | Vegetables | Gemüse | Légumes | Verduras
place.fridge.fruit | Meyve | Fruit | Obst | Fruits | Fruta
place.fridge.dairy | Süt ve yumurta | Dairy and eggs | Milch und Eier | Crèmerie | Lácteos y huevos
place.fridge.meat | Et ve balık | Meat and fish | Fleisch und Fisch | Viande et poisson | Carne y pescado
place.fridge.door | Kapak rafı | Door | Türfach | Porte | Puerta
place.freezer | Buzluk | Freezer | Gefrierfach | Congélateur | Congelador
place.cupboard.grains | Makarna, pirinç, ekmek | Pasta, rice, bread | Nudeln, Reis, Brot | Pâtes, riz, pain | Pasta, arroz, pan
place.cupboard.legumes | Bakliyat | Legumes | Hülsenfrüchte | Légumes secs | Legumbres
place.cupboard.baking | Un ve pasta malzemesi | Baking | Backzutaten | Pâtisserie | Repostería
place.cupboard.oils | Yağ ve sirke | Oil and vinegar | Öl und Essig | Huile et vinaigre | Aceite y vinagre
place.cupboard.spices | Baharat | Spices | Gewürze | Épices | Especias
place.cupboard.snacks | Atıştırmalık ve tatlı | Snacks and sweets | Snacks und Süßes | En-cas et sucré | Dulces y aperitivos
place.cupboard.other | Diğer | Other | Sonstiges | Autres | Otros
kitchen.all | Hepsi | Everything | Alles | Tout | Todo
kitchen.add | Evde ne var? Örneğin: 1 l süt | What do you have? For example: 1 l milk | Was ist da? Zum Beispiel: 1 l Milch | Qu'avez-vous ? Par exemple : 1 l de lait | ¿Qué tienes? Por ejemplo: 1 l de leche
kitchen.empty | Burada bir şey yok. | Nothing here. | Hier ist nichts. | Rien ici. | No hay nada aquí.
kitchen.none | Dolap boş. Yukarıdan ekle ya da market listesinde aldıklarını dolaba taşı. | The pantry is empty. Add something above, or move bought items here from a shopping list. | Der Vorrat ist leer. Füge oben etwas hinzu oder räume Gekauftes aus der Einkaufsliste ein. | Le placard est vide. Ajoutez un article ou rangez vos achats depuis une liste. | La despensa está vacía. Añade algo arriba o guarda aquí lo comprado.
kitchen.open | Aç | Open | Öffnen | Ouvrir | Abrir
kitchen.items | {n} ürün | Items: {n} | Artikel: {n} | Articles : {n} | Productos: {n}
kitchen.place | Raf | Shelf | Fach | Étagère | Estante
kitchen.bought | Alındığı gün | Bought on | Gekauft am | Acheté le | Comprado el
kitchen.expires | Son gün | Best before | Haltbar bis | À consommer avant | Consumir antes de
kitchen.date.hint | GG.AA.YYYY, boş bırakırsan tahmin edilir | DD.MM.YYYY, left empty it is estimated | TT.MM.JJJJ, leer wird geschätzt | JJ.MM.AAAA, estimé si vide | DD.MM.AAAA, se estima si está vacío
kitchen.date.bad | Tarihi 31.12.2026 gibi yaz. | Write the date like 31.12.2026. | Datum bitte wie 31.12.2026 schreiben. | Écrivez la date comme 31.12.2026. | Escribe la fecha como 31.12.2026.
kitchen.days | {n} gün | {n} days | {n} Tage | {n} jours | {n} días
kitchen.today | Bugün | Today | Heute | Aujourd'hui | Hoy
kitchen.tomorrow | Yarın | Tomorrow | Morgen | Demain | Mañana
kitchen.past | Tarihi geçti | Past its date | Abgelaufen | Date dépassée | Caducado
kitchen.guess | tahmini | estimated | geschätzt | estimé | estimado
kitchen.plus3 | +3 gün | +3 days | +3 Tage | +3 jours | +3 días
kitchen.plus7 | +1 hafta | +1 week | +1 Woche | +1 semaine | +1 semana
kitchen.note | Tahmini tarihler yalnızca hatırlatmadır. Paketin üstündeki tarih geçerlidir. | Estimated dates are only a reminder. The date on the package counts. | Geschätzte Daten sind nur eine Erinnerung. Es gilt das Datum auf der Packung. | Les dates estimées ne sont qu'un rappel. Fiez-vous à l'emballage. | Las fechas estimadas son solo un recordatorio. Vale la del envase.
kitchen.tobuy | Listeye ekle | Add to list | Auf die Liste | Ajouter à la liste | Añadir a la lista
shop.put.away | Alınanları dolaba taşı | Move bought items to pantry | Gekauftes einräumen | Ranger les achats | Guardar lo comprado
shop.put.done | {n} ürün dolaba taşındı | {n} moved to the pantry | {n} eingeräumt | {n} rangés | {n} guardados
shop.put.none | Önce aldıklarını işaretle. | Tick what you bought first. | Hake zuerst Gekauftes ab. | Cochez d'abord vos achats. | Marca primero lo comprado.

cookable.title | Ne pişirebilirim? | What can I cook? | Was kann ich kochen? | Que puis-je cuisiner ? | ¿Qué puedo cocinar?
cookable.none | Dolaptakilerle eşleşen tarif yok. Önce Dolap sayfasına evdekileri ekle. | No recipe matches your pantry. Add what you have on the Pantry page first. | Kein Rezept passt zum Vorrat. Trage zuerst ein, was da ist. | Aucune recette ne correspond. Remplissez d'abord le placard. | Ninguna receta coincide. Añade primero lo que tienes.
cookable.have | {n}/{all} malzeme evde | {n} of {all} at home | {n} von {all} da | {n} sur {all} à la maison | {n} de {all} en casa
cookable.missing | Eksik: {names} | Missing: {names} | Fehlt: {names} | Manque : {names} | Falta: {names}
cookable.saves | Kurtarır: {names} | Uses up: {names} | Verbraucht: {names} | À utiliser : {names} | Aprovecha: {names}
wheel.title | Bugün ne yesek? | What should we eat today? | Was essen wir heute? | On mange quoi aujourd'hui ? | ¿Qué comemos hoy?
wheel.spin | Çevir | Spin | Drehen | Tourner | Girar
wheel.time.any | Süre fark etmez | Any time | Zeit egal | Peu importe la durée | Cualquier duración
wheel.time | En çok {time} | Up to {time} | Höchstens {time} | {time} au plus | Hasta {time}
wheel.none | Bu seçime uyan tarif yok. | No recipe fits this choice. | Kein Rezept passt dazu. | Aucune recette ne convient. | Ninguna receta encaja.
wheel.open | Tarifi aç | Open recipe | Rezept öffnen | Ouvrir la recette | Abrir receta
notice.title | Yakında bitmesi gerekenler | Use these soon | Bald verbrauchen | À utiliser bientôt | Para usar pronto
notice.recipes | Bunlarla pişir: | Cook with them: | Damit kochen: | À cuisiner : | Cocina con esto:
notice.hide | Bugün gösterme | Hide for today | Heute ausblenden | Masquer aujourd'hui | Ocultar hoy

budget.left | Kalan | Left | Übrig | Reste | Queda
budget.over | Bütçe aşıldı | Over budget | Über dem Budget | Budget dépassé | Presupuesto superado
budget.spent | {spent} harcandı, bütçe {total} | {spent} spent of {total} | {spent} von {total} ausgegeben | {spent} dépensés sur {total} | {spent} gastados de {total}
budget.unset | Bütçe belirlenmedi | No budget set | Kein Budget festgelegt | Aucun budget défini | Sin presupuesto
budget.set | Bütçe belirle | Set budget | Budget festlegen | Définir le budget | Fijar presupuesto
budget.amount | Tutar | Amount | Betrag | Montant | Importe
budget.period | Süre | Period | Zeitraum | Période | Periodo
budget.week | Haftalık | Weekly | Wöchentlich | Par semaine | Semanal
budget.month | Aylık | Monthly | Monatlich | Par mois | Mensual
budget.by | Reyonlara göre | By aisle | Nach Abteilung | Par rayon | Por pasillo
budget.items | Harcamalar | Expenses | Ausgaben | Dépenses | Gastos
budget.none | Bu dönemde harcama yok. Market listesine eklenenler burada görünür. | No expenses in this period. Things you add to a shopping list appear here. | Keine Ausgaben in diesem Zeitraum. Einträge der Einkaufsliste erscheinen hier. | Aucune dépense. Les articles de vos listes apparaissent ici. | Sin gastos en este periodo. Lo que añadas a una lista aparece aquí.
budget.extra | Harcama ekle | Add expense | Ausgabe hinzufügen | Ajouter une dépense | Añadir gasto
budget.guess | tahmini | estimated | geschätzt | estimé | estimado
budget.paid | Ödediğin fiyat | Price you paid | Bezahlter Preis | Prix payé | Precio pagado
budget.not.bought | Almadım | Didn't buy | Nicht gekauft | Pas acheté | No lo compré
budget.bad | Sıfırdan büyük bir tutar yaz. | Enter an amount above zero. | Gib einen Betrag über null ein. | Saisissez un montant supérieur à zéro. | Escribe un importe mayor que cero.
budget.note | Tahmini fiyatlar kabaca hesaplanır. Fişteki tutarı yazarsan bütçe doğru olur. | Estimated prices are rough. Type in what you paid to keep the budget right. | Geschätzte Preise sind grob. Trage den bezahlten Preis ein. | Les prix estimés sont approximatifs. Saisissez le prix payé. | Los precios estimados son aproximados. Escribe lo que pagaste.
budget.list | Liste tutarı: {total} | List total: {total} | Summe der Liste: {total} | Total de la liste : {total} | Total de la lista: {total}

fact.kcal | Kalori | Calories | Kalorien | Calories | Calorías
fact.protein | Protein | Protein | Eiweiß | Protéines | Proteínas
fact.carbs | Karbonhidrat | Carbs | Kohlenhydrate | Glucides | Carbohidratos
fact.fat | Yağ | Fat | Fett | Lipides | Grasas
fact.serving | Bir porsiyonda | Per serving | Pro Portion | Par portion | Por porción
fact.about | yaklaşık | approx. | ungefähr | environ | aprox.
fact.unknown | Hesaba katılmayan: {names} | Not counted: {names} | Nicht mitgezählt: {names} | Non compté : {names} | Sin contar: {names}
fact.exact.hint | Biliyorsan bir porsiyonun değerlerini yaz. Boş bırakırsan malzemelerden tahmin edilir. | Enter the values of one serving if you know them. Left empty, they are estimated. | Werte pro Portion, falls bekannt. Leer wird geschätzt. | Valeurs d'une portion si vous les connaissez. Sinon elles sont estimées. | Valores de una porción si los sabes. Si no, se estiman.
fact.bad | Buraya sayı yaz ya da dördünü de boş bırak. | Enter numbers here, or leave all four empty. | Zahlen eingeben oder alle vier leer lassen. | Saisissez des nombres ou laissez les quatre vides. | Escribe números o deja los cuatro vacíos.
food.eaten | Bugün yediklerin | Eaten today | Heute gegessen | Mangé aujourd'hui | Comido hoy
food.none | Bu gün için kayıt yok. | Nothing recorded for this day. | Für diesen Tag ist nichts eingetragen. | Rien d'enregistré ce jour. | Nada registrado este día.
food.add | Yediğimi ekle | Add what I ate | Gegessenes eintragen | Ajouter un repas pris | Añadir lo que comí
food.ate | Bunu yedim | I ate this | Gegessen | Mangé | Comido
food.portions | Kaç porsiyon | Portions | Portionen | Portions | Porciones
food.per | Bir porsiyonun değerleri | Values of one portion | Werte einer Portion | Valeurs d'une portion | Valores de una porción
food.goals | Hedefler | Goals | Ziele | Objectifs | Objetivos
food.goals.hint | Kendi günlük hedeflerin. İstemezsen boş bırak. | Your own daily goals. Leave empty if you want none. | Deine Tagesziele. Leer lassen, wenn du keine möchtest. | Vos objectifs quotidiens. Laissez vide si vous n'en voulez pas. | Tus objetivos diarios. Déjalos vacíos si no quieres.
food.of | hedef {goal} | goal {goal} | Ziel {goal} | objectif {goal} | objetivo {goal}
food.week | Son yedi gün | Last seven days | Letzte sieben Tage | Sept derniers jours | Últimos siete días
food.added | {name} kaydedildi | {name} recorded | {name} eingetragen | {name} enregistré | {name} registrado
food.note | Değerler tahminidir ve sağlık önerisi değildir. | Values are estimates, not dietary advice. | Die Werte sind Schätzungen, keine Ernährungsberatung. | Valeurs estimées, sans valeur de conseil diététique. | Los valores son estimaciones, no consejo dietético.

allergy.title | Alerjiler | Allergies | Allergien | Allergies | Alergias
allergy.hint | Seçtiklerini içeren tariflerde uyarı çıkar ve bunlar önerilmez. | Recipes that contain these get a warning and are not suggested. | Rezepte damit bekommen eine Warnung und werden nicht vorgeschlagen. | Les recettes concernées affichent une alerte et ne sont pas proposées. | Las recetas que los contengan muestran un aviso y no se sugieren.
allergy.own | Listede olmayan bir şey | Something not listed | Etwas, das fehlt | Autre chose | Algo que no está en la lista
allergy.warning | Alerji uyarısı: {names} | Allergy warning: {names} | Allergiewarnung: {names} | Alerte allergie : {names} | Aviso de alergia: {names}
allergy.labels | Yalnızca malzeme adlarına bakılır. Etiketleri mutlaka kendin kontrol et. | Only ingredient names are checked. Always read the labels yourself. | Geprüft werden nur die Namen der Zutaten. Lies immer selbst die Etiketten. | Seuls les noms des ingrédients sont vérifiés. Lisez toujours les étiquettes. | Solo se revisan los nombres de los ingredientes. Lee siempre las etiquetas.
allergen.dairy | Süt ürünleri | Dairy | Milchprodukte | Produits laitiers | Lácteos
allergen.gluten | Gluten | Gluten | Gluten | Gluten | Gluten
allergen.eggs | Yumurta | Eggs | Eier | Œufs | Huevos
allergen.nuts | Sert kabuklu yemişler | Tree nuts | Schalenfrüchte | Fruits à coque | Frutos secos
allergen.peanuts | Yer fıstığı | Peanuts | Erdnüsse | Arachides | Cacahuetes
allergen.fish | Balık | Fish | Fisch | Poisson | Pescado
allergen.shellfish | Kabuklu deniz ürünleri | Shellfish | Krebs- und Weichtiere | Crustacés et mollusques | Marisco
allergen.soy | Soya | Soy | Soja | Soja | Soja
allergen.sesame | Susam | Sesame | Sesam | Sésame | Sésamo
swap.title | Yerine ne koyabilirim? | What can I use instead? | Was geht stattdessen? | Par quoi remplacer ? | ¿Qué uso en su lugar?
swap.instead | {amount} yerine: | Instead of {amount}: | Statt {amount}: | Au lieu de {amount} : | En lugar de {amount}:
swap.safe | alerjine uygun | fits your allergies | passt zu deinen Allergien | convient à vos allergies | apto para tus alergias
swap.none | Bu tarif için öneri yok. | No suggestions for this recipe. | Keine Vorschläge für dieses Rezept. | Aucune suggestion pour cette recette. | No hay sugerencias para esta receta.
pantry.has | dolapta | at home | vorhanden | à la maison | en casa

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


def number(value: float, digits: int = 0) -> str:
    text = f"{value:,.{digits}f}"
    return text.translate(str.maketrans(",.", ".,")) if comma() else text


def money(value: float) -> str:
    text = number(value, 0 if abs(value - round(value)) < .005 else 2)
    return f"{text} ₺" if comma() else f"₺{text}"


def read_number(text: str) -> float | None:
    """'1.250,50' and '1,250.50' and '12,5' are all understood; None when it is not a number."""
    text = text.replace("₺", "").replace(" ", "").strip()
    if "," in text and "." in text:
        last = max(text.rfind(","), text.rfind("."))
        text = text[:last].replace(",", "").replace(".", "") + "." + text[last + 1:]
    elif text.count(".") == 1 and comma() and len(text.split(".")[1]) == 3:
        text = text.replace(".", "")  # 1.250 is a thousand and more in these languages
    try:
        value = float(text.replace(",", "."))
    except ValueError:
        return None
    return value if 0 <= value < 10**9 else None


def short_date(iso: str) -> str:
    return date.fromisoformat(iso).strftime("%d.%m.%Y") if iso else ""


def read_date(text: str) -> str | None:
    """'31.12.2026', '31/12/26' or '2026-12-31' as an ISO date; '' stays ''; None when unclear."""
    parts = [p for p in text.replace("/", ".").replace("-", ".").split(".") if p.strip()]
    if not parts:
        return ""
    try:
        first, month, last = map(int, parts)
        year, day = (first, last) if first > 31 else (last, first)
        return date(year + 2000 if year < 100 else year, month, day).isoformat()
    except ValueError:
        return None


def capital(text: str) -> str:
    first = {"i": "İ"}.get(text[:1], text[:1].upper()) if language == "tr" else text[:1].upper()
    return first + text[1:]


def month_name(day: date) -> str:
    return capital(t("months").split(",")[day.month - 1])


def day_name(day: date, short: bool = False) -> str:
    if short and language == "tr":  # the first letters of Cuma and Cumartesi are the same
        return ("Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz")[day.weekday()]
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
