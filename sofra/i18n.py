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
budget.note | Tahmini fiyatlar kabadır. Ödediğini yazdıkça sonraki tahminler senin fiyatlarına göre yapılır. | Estimates are rough. Type in what you paid, and later estimates follow your prices. | Schätzungen sind grob. Trage den Preis ein, spätere Schätzungen richten sich danach. | Estimations approximatives. Saisissez le prix payé, les suivantes en tiendront compte. | Son estimaciones. Escribe lo que pagaste y las siguientes usarán tus precios.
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

nav.discover | Keşfet | Discover | Entdecken | Découvrir | Descubrir
nav.chat | Yardımcı | Assistant | Assistent | Assistant | Asistente
net.offline | İnternete ulaşılamadı. Bağlantını kontrol edip yeniden dene. | Could not reach the internet. Check the connection and try again. | Keine Internetverbindung. Prüfe sie und versuche es erneut. | Connexion impossible. Vérifiez internet et réessayez. | Sin conexión. Compruébala e inténtalo de nuevo.
net.status | Site isteği kabul etmedi (hata {status}). | The site refused the request (error {status}). | Die Seite hat abgelehnt (Fehler {status}). | Le site a refusé la demande (erreur {status}). | El sitio rechazó la petición (error {status}).
net.size | Bu sayfa çok büyük. | This page is too large. | Diese Seite ist zu groß. | Cette page est trop lourde. | Esta página es demasiado grande.
net.address | Bu adres doğru görünmüyor. | This address does not look right. | Diese Adresse stimmt nicht. | Cette adresse semble incorrecte. | Esta dirección no parece correcta.
net.answer | Gelen yanıt okunamadı. | The answer could not be read. | Die Antwort war nicht lesbar. | Réponse illisible. | No se pudo leer la respuesta.
net.wait | Bekle… | One moment… | Einen Moment… | Un instant… | Un momento…

find.browse | Tarif ara | Browse | Stöbern | Parcourir | Explorar
find.web | Siteden al | From a website | Von einer Website | Depuis un site | De una web
find.text | Metinden al | From text | Aus Text | Depuis un texte | De un texto
find.file | Dosyadan al | From a file | Aus einer Datei | Depuis un fichier | De un archivo
find.search | Yemek adı (İngilizce), örneğin: soup | Name of a dish in English, for example: soup | Gericht auf Englisch, zum Beispiel: soup | Nom du plat en anglais, par exemple : soup | Plato en inglés, por ejemplo: soup
find.surprise | Rastgele bir tarif | A random recipe | Ein zufälliges Rezept | Une recette au hasard | Una receta al azar
find.category | Tür seç | Choose a kind | Art wählen | Choisir un type | Elige un tipo
find.none | Sonuç yok. Başka bir kelime dene. | No results. Try another word. | Keine Treffer. Versuche ein anderes Wort. | Aucun résultat. Essayez un autre mot. | Sin resultados. Prueba con otra palabra.
find.credit | Tarifler TheMealDB'den gelir ve İngilizcedir. | Recipes come from TheMealDB and are in English. | Die Rezepte stammen von TheMealDB und sind auf Englisch. | Les recettes viennent de TheMealDB, en anglais. | Las recetas vienen de TheMealDB y están en inglés.
find.start | Bir kelime yaz, bir tür seç ya da şansına bırak. | Type a word, choose a kind, or leave it to chance. | Gib ein Wort ein, wähle eine Art oder überlass es dem Zufall. | Tapez un mot, choisissez un type ou laissez faire le hasard. | Escribe una palabra, elige un tipo o déjalo al azar.
find.more | Daha fazla | More | Mehr | Plus | Más
find.keep | Tariflerime ekle | Add to my recipes | Zu meinen Rezepten | Ajouter à mes recettes | Añadir a mis recetas
find.kept | {name} tariflerine eklendi | {name} added to your recipes | {name} hinzugefügt | {name} ajouté à vos recettes | {name} añadida a tus recetas
find.have | Bu tarif sende zaten var. | You already have this recipe. | Dieses Rezept hast du schon. | Vous avez déjà cette recette. | Ya tienes esta receta.
find.all | Toplu ekle | Add many | Viele hinzufügen | Ajouter en lot | Añadir varias
find.all.ask | Hangileri tariflerine eklensin? | Which ones do you want? | Welche möchtest du? | Lesquelles voulez-vous ? | ¿Cuáles quieres?
find.all.every | Bütün türler, bütün yemekler | Every kind, every dish | Alle Arten, alle Gerichte | Tous les types, tous les plats | Todos los tipos, todos los platos
find.all.these | Ekrandaki sonuçlar ({n}) | The results on screen ({n}) | Die Treffer hier ({n}) | Les résultats affichés ({n}) | Los resultados en pantalla ({n})
find.all.note | Tarifler fotoğraflarıyla iner. Hepsi yaklaşık 800 tariftir, birkaç dakika sürer. | Recipes come with photos. All of them are about 800 and take a few minutes. | Rezepte kommen mit Fotos. Alle zusammen sind es etwa 800, das dauert einige Minuten. | Les recettes arrivent avec leurs photos. Le tout fait environ 800 recettes et prend quelques minutes. | Las recetas llegan con fotos. Todas son unas 800 y tardan unos minutos.
find.all.look | Liste alınıyor… | Getting the list… | Liste wird geholt … | Récupération de la liste… | Obteniendo la lista…
find.all.busy | Tarifler ekleniyor | Adding recipes | Rezepte werden hinzugefügt | Ajout des recettes | Añadiendo recetas
find.all.count | {done} / {total} | {done} / {total} | {done} / {total} | {done} / {total} | {done} / {total}
find.all.done | {n} yeni tarif eklendi. | {n} new recipes added. | {n} neue Rezepte hinzugefügt. | {n} nouvelles recettes ajoutées. | {n} recetas nuevas añadidas.
find.all.stop | Durdur | Stop | Anhalten | Arrêter | Parar
kind.beef | Dana eti | Beef | Rind | Bœuf | Ternera
kind.breakfast | Kahvaltı | Breakfast | Frühstück | Petit-déjeuner | Desayuno
kind.chicken | Tavuk | Chicken | Hähnchen | Poulet | Pollo
kind.dessert | Tatlılar | Desserts | Desserts | Desserts | Postres
kind.goat | Keçi eti | Goat | Ziege | Chèvre | Cabra
kind.lamb | Kuzu eti | Lamb | Lamm | Agneau | Cordero
kind.miscellaneous | Diğer | Other | Sonstiges | Divers | Otros
kind.pasta | Makarna | Pasta | Pasta | Pâtes | Pasta
kind.pork | Domuz eti | Pork | Schwein | Porc | Cerdo
kind.seafood | Deniz ürünleri | Seafood | Fisch und Meeresfrüchte | Poisson et fruits de mer | Pescado y marisco
kind.side | Garnitürler | Sides | Beilagen | Accompagnements | Guarniciones
kind.starter | Başlangıçlar | Starters | Vorspeisen | Entrées | Entrantes
kind.vegan | Vegan | Vegan | Vegan | Végane | Vegano
kind.vegetarian | Vejetaryen | Vegetarian | Vegetarisch | Végétarien | Vegetariano
find.address | Tarif sayfasının adresi | Address of the recipe page | Adresse der Rezeptseite | Adresse de la page | Dirección de la página
find.get | Tarifi getir | Get the recipe | Rezept holen | Récupérer | Traer la receta
find.web.none | Bu sayfada tarif bulunamadı. Metni kopyalayıp “Metinden al” bölümüne yapıştırabilirsin. | No recipe found on this page. You can copy the text and paste it under “From text”. | Kein Rezept gefunden. Kopiere den Text und füge ihn unter „Aus Text“ ein. | Aucune recette trouvée. Copiez le texte dans « Depuis un texte ». | No se encontró receta. Copia el texto y pégalo en «De un texto».
find.marks | Sık kullandığın siteler | Your sites | Deine Seiten | Vos sites | Tus sitios
find.marks.none | Adresi yazıp yıldıza basarsan burada durur. | Type an address and press the star to keep it here. | Adresse eingeben und auf den Stern drücken. | Tapez une adresse puis cliquez sur l'étoile. | Escribe una dirección y pulsa la estrella.
find.mark | Siteyi sakla | Keep this site | Seite merken | Garder ce site | Guardar este sitio
find.site.open | Siteyi aç | Open site | Seite öffnen | Ouvrir le site | Abrir el sitio
find.text.hint | İlk satır tarifin adı olsun. “Malzemeler” ve “Yapılışı” başlıkları varsa onlara göre ayrılır. | The first line is the name. Headings such as “Ingredients” and “Directions” are used when present. | Die erste Zeile ist der Name. Überschriften wie „Zutaten“ und „Zubereitung“ werden erkannt. | La première ligne est le nom. Les titres « Ingrédients » et « Préparation » sont reconnus. | La primera línea es el nombre. Se reconocen títulos como «Ingredientes» y «Preparación».
find.text.none | Bu metinden tarif çıkmadı. | No recipe could be read from this text. | Aus diesem Text ließ sich kein Rezept lesen. | Aucune recette lisible dans ce texte. | No se pudo leer una receta en este texto.
find.text.go | Tarife çevir | Turn into a recipe | In ein Rezept umwandeln | Convertir en recette | Convertir en receta
find.file.hint | Başka bir Sofra'dan gelen .sofra dosyasını seç. | Choose a .sofra file from another Sofra. | Wähle eine .sofra-Datei aus einem anderen Sofra. | Choisissez un fichier .sofra venant d'un autre Sofra. | Elige un archivo .sofra de otro Sofra.
find.file.go | Dosya seç | Choose file | Datei wählen | Choisir un fichier | Elegir archivo
find.file.bad | Bu dosya bir Sofra tarif dosyası değil. | This is not a Sofra recipe file. | Das ist keine Sofra-Rezeptdatei. | Ce n'est pas un fichier de recettes Sofra. | No es un archivo de recetas de Sofra.
find.file.done | {n} tarif eklendi | Recipes added: {n} | Rezepte hinzugefügt: {n} | Recettes ajoutées : {n} | Recetas añadidas: {n}

share | Paylaş | Share | Teilen | Partager | Compartir
share.pdf | PDF yap | Make a PDF | PDF erstellen | Créer un PDF | Crear PDF
share.copy | Yazı olarak kopyala | Copy as text | Als Text kopieren | Copier le texte | Copiar como texto
share.copied | Tarif kopyalandı | Recipe copied | Rezept kopiert | Recette copiée | Receta copiada
share.mail | E-postayla gönder | Send by email | Per E-Mail senden | Envoyer par e-mail | Enviar por correo
share.file | Tarif dosyası olarak kaydet | Save as a recipe file | Als Rezeptdatei speichern | Enregistrer en fichier recette | Guardar como archivo
share.library | Bunun için bir kütüphane eksik. Şunu çalıştır: {command} | A library is missing for this. Run: {command} | Dafür fehlt eine Bibliothek. Führe aus: {command} | Il manque une bibliothèque. Lancez : {command} | Falta una biblioteca. Ejecuta: {command}
phone.title | Telefona gönder | Send to phone | Ans Handy senden | Envoyer au téléphone | Enviar al teléfono
phone.text | Liste | List | Liste | Liste | Lista
phone.live | Canlı bağlantı | Live link | Live-Link | Lien en direct | Enlace en vivo
phone.text.hint | Telefonunun kamerasıyla okut. Liste kodun içinde, internet gerekmez. | Point your phone's camera at it. The list is in the code itself, no internet needed. | Mit der Handykamera scannen. Die Liste steckt im Code, ohne Internet. | Scannez avec le téléphone. La liste est dans le code, sans internet. | Escanéalo con el teléfono. La lista va en el código, sin internet.
phone.live.hint | Aynı Wi-Fi'daki telefonla okut. İşaretlediklerin burada da işaretlenir. Bu pencere kapanınca bağlantı biter. | Scan with a phone on the same Wi-Fi. What you tick there is ticked here. The link ends when this window closes. | Mit einem Handy im selben WLAN scannen. Abgehaktes erscheint hier. Der Link endet mit diesem Fenster. | Scannez depuis le même Wi-Fi. Ce qui est coché l'est aussi ici. Le lien s'arrête avec cette fenêtre. | Escanea desde la misma Wi-Fi. Lo que marques se marca aquí. El enlace termina al cerrar esta ventana.
phone.firewall | Windows izin sorarsa “İzin ver”i seç. | If Windows asks, choose “Allow”. | Falls Windows fragt, „Zulassen“ wählen. | Si Windows demande, choisissez « Autoriser ». | Si Windows pregunta, elige «Permitir».
phone.empty | Listede alınacak bir şey yok. | There is nothing left to buy on the list. | Auf der Liste ist nichts offen. | Il n'y a rien à acheter. | No queda nada por comprar.
phone.long | Liste koda sığmıyor. Canlı bağlantıyı kullan. | The list does not fit in a code. Use the live link. | Die Liste passt nicht in den Code. Nutze den Live-Link. | La liste ne tient pas dans le code. Utilisez le lien en direct. | La lista no cabe en el código. Usa el enlace en vivo.

code.title | Barkodla ekle | Add by barcode | Per Barcode hinzufügen | Ajouter par code-barres | Añadir por código
code.number | Barkodun altındaki numara | The number under the bars | Die Nummer unter den Strichen | Le numéro sous les barres | El número bajo las barras
code.photo | Fotoğraftan oku | Read from a photo | Aus Foto lesen | Lire sur une photo | Leer de una foto
code.unread | Fotoğrafta barkod okunamadı. Daha yakından ve düz çek ya da numarayı yaz. | No barcode could be read. Take a closer, straight photo or type the number. | Kein Barcode lesbar. Näher und gerade fotografieren oder Nummer eintippen. | Code illisible. Photographiez de plus près ou tapez le numéro. | No se pudo leer. Haz la foto más cerca o escribe el número.
code.bad | Bu numara doğru değil. 8 ya da 13 rakam olmalı. | This number is not right. It has 8 or 13 digits. | Diese Nummer stimmt nicht. Sie hat 8 oder 13 Ziffern. | Numéro incorrect. Il a 8 ou 13 chiffres. | Número incorrecto. Tiene 8 o 13 cifras.
code.find | Bul | Look up | Suchen | Chercher | Buscar
code.unknown | Bu ürün bilinmiyor. Adını bir kez yaz, sonra hatırlanır. | This product is not known. Type its name once and it is remembered. | Unbekanntes Produkt. Gib den Namen einmal ein, er wird gemerkt. | Produit inconnu. Tapez son nom une fois, il sera retenu. | Producto desconocido. Escribe su nombre una vez y se recordará.
code.credit | Ürün adları Open Food Facts'ten gelir, yalnızca numara gönderilir. | Names come from Open Food Facts; only the number is sent. | Namen kommen von Open Food Facts, nur die Nummer wird gesendet. | Noms fournis par Open Food Facts ; seul le numéro est envoyé. | Los nombres vienen de Open Food Facts; solo se envía el número.

read.on | Sesli oku | Read aloud | Vorlesen | Lire à voix haute | Leer en voz alta
read.none | Bu bilgisayarda konuşma sesi bulunamadı. | No voice was found on this computer. | Auf diesem Computer wurde keine Stimme gefunden. | Aucune voix trouvée sur cet ordinateur. | No se encontró ninguna voz en este equipo.
pictures | Resimler | Pictures | Bilder | Images | Imágenes
pictures.tip | Malzeme resimleri TheMealDB'den indirilir | Ingredient pictures are downloaded from TheMealDB | Zutatenbilder kommen von TheMealDB | Images téléchargées depuis TheMealDB | Las imágenes se descargan de TheMealDB
price.look | Fiyatına bak | Check prices | Preise ansehen | Voir les prix | Ver precios

set.auto | Her gün kendiliğinden yedekle, son beşini sakla | Back up every day by itself, keep the newest five | Täglich automatisch sichern, die letzten fünf behalten | Sauvegarder chaque jour, garder les cinq dernières | Copia diaria automática, guardar las cinco últimas
set.auto.where | Yedek klasörü | Backup folder | Sicherungsordner | Dossier de sauvegarde | Carpeta de copias
set.auto.change | Değiştir | Change | Ändern | Modifier | Cambiar
set.auto.failed | Günlük yedek alınamadı. Ayarlardan başka bir klasör seç. | The daily backup failed. Choose another folder in Settings. | Die tägliche Sicherung schlug fehl. Wähle einen anderen Ordner. | La sauvegarde a échoué. Choisissez un autre dossier. | La copia diaria falló. Elige otra carpeta en Ajustes.
set.ai | Yapay zekâ yardımcısı | AI assistant | KI-Assistent | Assistant IA | Asistente de IA
set.ai.hint | Kendi anahtarınla çalışır. Sorduğun şeyler ve yanıt için gereken tariflerin, planın ve dolabın seçtiğin hizmete gider. | Works with your own key. What you ask, and the recipes, plan and pantry needed to answer, go to the service you choose. | Läuft mit deinem eigenen Schlüssel. Fragen und die nötigen Rezepte, Pläne und Vorräte gehen an den gewählten Dienst. | Fonctionne avec votre clé. Vos questions et les recettes, menus et provisions utiles vont au service choisi. | Funciona con tu clave. Tus preguntas y las recetas, planes y despensa necesarios van al servicio elegido.
set.ai.off | Kapalı | Off | Aus | Désactivé | Desactivado
set.ai.custom | Başka | Other | Anderer | Autre | Otro
set.ai.key | Anahtar | Key | Schlüssel | Clé | Clave
set.ai.key.get | Anahtar al | Get a key | Schlüssel holen | Obtenir une clé | Obtener clave
set.ai.key.hint | Anahtar yalnızca bu bilgisayarda durur, yedeklere girmez. | The key stays on this computer and is never in a backup. | Der Schlüssel bleibt auf diesem Computer und ist in keiner Sicherung. | La clé reste sur cet ordinateur, jamais dans une sauvegarde. | La clave se queda en este equipo y no va en las copias.
set.ai.address | Hizmetin adresi | Address of the service | Adresse des Dienstes | Adresse du service | Dirección del servicio
set.ai.model | Model | Model | Modell | Modèle | Modelo
set.ai.models | Modelleri getir | Find models | Modelle suchen | Lister les modèles | Buscar modelos

chat.hint | Bir şey yaz. Örneğin: salıya menemen ekle | Type something. For example: add menemen on tuesday | Schreib auf Englisch, zum Beispiel: add soup on tuesday | Écrivez en anglais, par exemple : add soup on tuesday | Escribe en inglés, por ejemplo: add soup on tuesday
chat.hint.ai | Sor ya da iste | Ask or tell | Frag oder bitte | Demandez | Pregunta o pide
chat.examples | Şunları yazabilirsin:¶• salıya menemen ekle¶• listeye süt ve ekmek ekle¶• 20 dakikadan kısa çorba göster¶• 10 dakikalık sayaç kur¶• dolaba 6 yumurta ekle¶• ne pişirebilirim?¶• bitmek üzere olanlar¶• 2 porsiyon menemen yedim¶• bana sürpriz yap | You can type:¶• add menemen on tuesday¶• add milk and bread to the list¶• show soups under 20 minutes¶• set a 10 minute timer¶• add 6 eggs to the pantry¶• what can I cook?¶• what is about to expire¶• I ate 2 portions of menemen¶• surprise me | Kurze Befehle gehen auf Englisch oder Türkisch:¶• add soup on tuesday¶• add milk and bread to the list¶• show soups under 20 minutes¶• set a 10 minute timer¶• what can I cook?¶• surprise me | Les commandes s'écrivent en anglais ou en turc :¶• add soup on tuesday¶• add milk and bread to the list¶• show soups under 20 minutes¶• set a 10 minute timer¶• what can I cook?¶• surprise me | Las órdenes se escriben en inglés o turco:¶• add soup on tuesday¶• add milk and bread to the list¶• show soups under 20 minutes¶• set a 10 minute timer¶• what can I cook?¶• surprise me
chat.unknown | Bunu anlayamadım. | I did not understand that. | Das habe ich nicht verstanden. | Je n'ai pas compris. | No lo he entendido.
chat.setup | Serbest sorular ve dolabının fotoğrafından tarif için Ayarlar'dan bir yapay zekâ hizmeti bağlayabilirsin. | For free questions, and recipes from a photo of your fridge, connect an AI service in Settings. | Für freie Fragen und Rezepte vom Kühlschrankfoto verbinde in den Einstellungen einen KI-Dienst. | Pour des questions libres et des idées d'après une photo du frigo, connectez un service d'IA dans Réglages. | Para preguntas libres y recetas a partir de una foto de tu nevera, conecta un servicio de IA en Ajustes.
chat.photo | Fotoğraf ekle | Add a photo | Foto hinzufügen | Ajouter une photo | Añadir foto
chat.photo.ask | Bu fotoğraftaki malzemelerle ne pişirebilirim? | What can I cook with what is in this photo? | Was kann ich mit den Zutaten auf diesem Foto kochen? | Que puis-je cuisiner avec ce qu'on voit sur cette photo ? | ¿Qué puedo cocinar con lo que se ve en esta foto?
chat.photo.with | Fotoğraf: {name} | Photo: {name} | Foto: {name} | Photo : {name} | Foto: {name}
chat.send | Gönder | Send | Senden | Envoyer | Enviar
chat.new | Yeni konuşma | New conversation | Neues Gespräch | Nouvelle conversation | Conversación nueva
chat.thinking | Düşünüyor… | Thinking… | Denkt nach… | Réflexion… | Pensando…
ai.none | Önce Ayarlar'dan bir hizmet seç. | Choose a service in Settings first. | Wähle zuerst einen Dienst in den Einstellungen. | Choisissez d'abord un service dans Réglages. | Elige antes un servicio en Ajustes.
ai.library | Claude için bir kütüphane eksik. Şunu çalıştır: pip install anthropic | A library is missing for Claude. Run: pip install anthropic | Für Claude fehlt eine Bibliothek: pip install anthropic | Il manque une bibliothèque pour Claude : pip install anthropic | Falta una biblioteca para Claude: pip install anthropic
ai.key | Hizmet anahtarı kabul etmedi. Ayarlar'dan kontrol et. | The service did not accept the key. Check it in Settings. | Der Dienst hat den Schlüssel abgelehnt. Prüfe ihn in den Einstellungen. | Clé refusée par le service. Vérifiez-la dans Réglages. | El servicio no aceptó la clave. Revísala en Ajustes.
ai.model | Bu model bulunamadı. Ayarlar'dan bir model seç. | That model was not found. Choose one in Settings. | Modell nicht gefunden. Wähle eines in den Einstellungen. | Modèle introuvable. Choisissez-en un dans Réglages. | Modelo no encontrado. Elige uno en Ajustes.
ai.limit | Hizmetin sınırına gelindi. Biraz bekleyip yeniden dene. | The service's limit was reached. Wait a little and try again. | Das Limit des Dienstes ist erreicht. Warte etwas. | Limite du service atteinte. Patientez un peu. | Se alcanzó el límite del servicio. Espera un poco.
ai.answer | Hizmet bir hatayla yanıt verdi. | The service answered with an error. | Der Dienst meldete einen Fehler. | Le service a répondu par une erreur. | El servicio respondió con un error.
ai.address | Hizmetin adresi https:// ile başlamalı. | The address of the service has to start with https://. | Die Adresse muss mit https:// beginnen. | L'adresse doit commencer par https://. | La dirección debe empezar por https://.
ai.refused | Hizmet bu isteği yanıtlamadı. | The service declined this request. | Der Dienst hat diese Anfrage abgelehnt. | Le service a refusé cette demande. | El servicio rechazó esta petición.
ai.long | Yanıt çok uzadığı için yarıda kaldı. | The answer was cut short because it was too long. | Die Antwort war zu lang und wurde gekürzt. | Réponse trop longue, elle a été coupée. | La respuesta era demasiado larga y se cortó.
ai.rounds | Bu istek çok uzun sürdü. Daha küçük parçalarla dene. | This took too many steps. Try smaller requests. | Das waren zu viele Schritte. Versuche es kleiner. | Trop d'étapes. Essayez une demande plus simple. | Demasiados pasos. Prueba con algo más corto.
act.no.recipe | “{name}” adında bir tarif bulamadım. | I found no recipe called “{name}”. | Kein Rezept namens „{name}“ gefunden. | Aucune recette nommée « {name} ». | No encontré la receta «{name}».
act.no.items | Ne ekleneceğini yaz. | Say what to add. | Schreib, was hinzugefügt werden soll. | Dites quoi ajouter. | Di qué hay que añadir.
act.found | {n} tarif buldum: | Recipes found: {n} | Gefundene Rezepte: {n} | Recettes trouvées : {n} | Recetas encontradas: {n}
act.found.none | Buna uyan tarif yok. | No recipe fits that. | Kein Rezept passt dazu. | Aucune recette ne convient. | Ninguna receta encaja.
act.opened | {name} açıldı. | {name} is open. | {name} ist geöffnet. | {name} est ouverte. | {name} está abierta.
act.saved | {name} tariflerine eklendi. | {name} was added to your recipes. | {name} wurde hinzugefügt. | {name} a été ajoutée. | {name} se ha añadido.
act.planned | {name} planlandı: {day}, {slot}. | {name} is planned for {day}, {slot}. | {name} ist geplant: {day}, {slot}. | {name} est prévu : {day}, {slot}. | {name} está planificado: {day}, {slot}.
act.plan.empty | Planda bir şey yok. | Nothing is planned. | Es ist nichts geplant. | Rien de prévu. | No hay nada planificado.
act.listed | {names} eklendi ({list}) | Added to {list}: {names} | Auf {list}: {names} | Ajouté à {list} : {names} | Añadido a {list}: {names}
act.list.empty | Listede alınacak bir şey yok. | There is nothing to buy. | Es gibt nichts einzukaufen. | Rien à acheter. | No hay nada que comprar.
act.stocked | Dolaba eklendi: {names} | Added to the pantry: {names} | Im Vorrat: {names} | Ajouté aux provisions : {names} | Añadido a la despensa: {names}
act.pantry.empty | Dolap boş görünüyor. | The pantry is empty. | Der Vorrat ist leer. | Les provisions sont vides. | La despensa está vacía.
act.nothing.due | Yakında bitmesi gereken bir şey yok. | Nothing has to be used soon. | Es muss nichts bald verbraucht werden. | Rien à utiliser d'urgence. | No hay nada que usar pronto.
act.surprise | Bugün şunu dene: {name} | Try this today: {name} | Probier heute: {name} | Essayez aujourd'hui : {name} | Prueba hoy: {name}
act.timer | Sayaç başladı: {time} | Timer started: {time} | Timer gestartet: {time} | Minuteur lancé : {time} | Temporizador iniciado: {time}
act.ate | {name} kaydedildi: {kcal} kcal | {name} recorded: {kcal} kcal | {name} eingetragen: {kcal} kcal | {name} enregistré : {kcal} kcal | {name} registrado: {kcal} kcal
nav.community | Topluluk | Community | Community | Communauté | Comunidad
com.intro | Sofra'nın merkezi bir sunucusu yok. Bir kişi küçük bir sunucu açar, ötekiler adresini buraya yazar. Paylaşılanları o sunucuya bağlanan herkes görür. | Sofra has no central server. One person runs a small one and the others enter its address here. Everyone who connects to it sees what is shared. | Sofra hat keinen zentralen Server. Eine Person betreibt einen kleinen, die anderen geben hier dessen Adresse ein. Wer sich verbindet, sieht alles Geteilte. | Sofra n'a pas de serveur central. Une personne en lance un petit et les autres saisissent son adresse ici. Tous ceux qui s'y connectent voient les partages. | Sofra no tiene servidor central. Una persona pone uno pequeño y los demás escriben aquí su dirección. Todos los que se conectan ven lo compartido.
com.server | Sunucunun adresi | Address of the server | Adresse des Servers | Adresse du serveur | Dirección del servidor
com.connect | Bağlan | Connect | Verbinden | Se connecter | Conectar
com.run | Sunucu açmak için: {command} | To run a server: {command} | Einen Server starten: {command} | Pour lancer un serveur : {command} | Para abrir un servidor: {command}
com.disconnect | Bağlantıyı kes | Disconnect | Trennen | Se déconnecter du serveur | Desconectar
com.search | Tarif, malzeme ya da kişi ara | Search recipes, ingredients or people | Rezepte, Zutaten oder Personen | Recette, ingrédient ou personne | Receta, ingrediente o persona
com.none | Burada henüz tarif yok. | There are no recipes here yet. | Hier gibt es noch keine Rezepte. | Aucune recette pour l'instant. | Aún no hay recetas.
com.share | Tarif paylaş | Share a recipe | Rezept teilen | Partager une recette | Compartir receta
com.share.what | Adı, açıklaması, malzemeleri, yapılışı, süreleri, kaynağı ve fotoğrafı paylaşılır. Notların, puanın ve kategorilerin paylaşılmaz. | The name, description, ingredients, directions, times, source and photo are shared. Your notes, rating and categories are not. | Geteilt werden Name, Beschreibung, Zutaten, Zubereitung, Zeiten, Quelle und Foto. Notizen, Bewertung und Kategorien nicht. | Sont partagés : nom, description, ingrédients, préparation, temps, source et photo. Pas vos notes, avis ni catégories. | Se comparten nombre, descripción, ingredientes, preparación, tiempos, fuente y foto. No tus notas, puntuación ni categorías.
com.shared | {name} paylaşıldı | {name} was shared | {name} wurde geteilt | {name} est partagée | {name} compartida
com.signin | Giriş yap | Sign in | Anmelden | Se connecter | Iniciar sesión
com.join | Hesap aç | Create an account | Konto erstellen | Créer un compte | Crear cuenta
com.signout | Çıkış yap | Sign out | Abmelden | Se déconnecter | Cerrar sesión
com.name | Kullanıcı adı | User name | Benutzername | Nom d'utilisateur | Nombre de usuario
com.password | Parola | Password | Passwort | Mot de passe | Contraseña
com.password.hint | En az 8 karakter. Başka yerde kullandığın bir parolayı yazma. | At least 8 characters. Do not reuse a password from elsewhere. | Mindestens 8 Zeichen. Verwende kein Passwort von anderswo. | Au moins 8 caractères. N'utilisez pas un mot de passe déjà employé ailleurs. | Al menos 8 caracteres. No uses una contraseña de otro sitio.
com.admin | Yönetici anahtarı | Admin key | Admin-Schlüssel | Clé d'administration | Clave de administración
com.reports | Şikâyetler | Reports | Meldungen | Signalements | Denuncias
com.reports.none | Şikâyet yok. | No reports. | Keine Meldungen. | Aucun signalement. | No hay denuncias.
com.comments | Yorumlar | Comments | Kommentare | Commentaires | Comentarios
com.comments.none | Henüz yorum yok. | No comments yet. | Noch keine Kommentare. | Aucun commentaire. | Aún no hay comentarios.
com.comment | Yorum yaz | Write a comment | Kommentar schreiben | Écrire un commentaire | Escribir un comentario
com.report | Şikâyet et | Report | Melden | Signaler | Denunciar
com.report.why | Sorun ne? Sunucuyu işleten kişi okur. | What is wrong? The person who runs the server reads this. | Was stimmt nicht? Das liest, wer den Server betreibt. | Quel est le problème ? Lu par la personne qui gère le serveur. | ¿Qué pasa? Lo lee quien lleva el servidor.
com.reported | Şikâyetin iletildi. | Your report was sent. | Deine Meldung wurde gesendet. | Signalement envoyé. | Denuncia enviada.
com.hide | {name} adlı kişiyi gizle | Hide {name} | {name} ausblenden | Masquer {name} | Ocultar a {name}
com.hidden | {name} artık görünmeyecek | {name} is now hidden | {name} wird ausgeblendet | {name} est masqué | {name} ya no se verá
com.unhide | Gizlenen {n} kişiyi yeniden göster | Show the {n} hidden people again | {n} ausgeblendete Personen wieder zeigen | Réafficher les {n} personnes masquées | Volver a mostrar a {n} personas ocultas
com.delete.ask | Bu paylaşım herkes için silinsin mi? Geri alınamaz. | Delete this for everyone? This cannot be undone. | Für alle löschen? Das lässt sich nicht rückgängig machen. | Supprimer pour tout le monde ? C'est définitif. | ¿Eliminar para todos? No se puede deshacer.
com.address | Bu adres doğru görünmüyor. | This address does not look right. | Diese Adresse stimmt nicht. | Cette adresse semble incorrecte. | Esta dirección no parece correcta.
com.unsafe | İnternetteki bir sunucu için adres https:// ile başlamalı, yoksa parolan açıkta gider. | For a server on the internet the address has to start with https://, or your password travels unprotected. | Für einen Server im Internet muss die Adresse mit https:// beginnen, sonst ist dein Passwort ungeschützt. | Pour un serveur sur internet, l'adresse doit commencer par https://, sinon votre mot de passe circule en clair. | Para un servidor en internet la dirección debe empezar por https://; si no, tu contraseña viaja sin protección.
com.offline | Bu adreste bir Sofra sunucusu bulunamadı. | No Sofra server was found at this address. | Unter dieser Adresse wurde kein Sofra-Server gefunden. | Aucun serveur Sofra à cette adresse. | No hay ningún servidor Sofra en esta dirección.
com.no.name | Ad 3 ile 24 karakter arasında olmalı: harf, rakam, nokta, tire ya da alt çizgi. | The name needs 3 to 24 letters, digits, dots, dashes or underscores. | Der Name braucht 3 bis 24 Buchstaben, Ziffern, Punkte, Binde- oder Unterstriche. | Le nom doit avoir 3 à 24 lettres, chiffres, points ou tirets. | El nombre debe tener de 3 a 24 letras, números, puntos o guiones.
com.no.password | Parola en az 8 karakter olmalı. | The password needs at least 8 characters. | Das Passwort braucht mindestens 8 Zeichen. | Le mot de passe doit avoir au moins 8 caractères. | La contraseña debe tener al menos 8 caracteres.
com.no.taken | Bu ad alınmış. | This name is taken. | Dieser Name ist vergeben. | Ce nom est déjà pris. | Ese nombre ya está en uso.
com.no.wrong | Ad ya da parola yanlış. | The name or the password is wrong. | Name oder Passwort ist falsch. | Nom ou mot de passe incorrect. | Nombre o contraseña incorrectos.
com.no.slow | Çok fazla deneme oldu. Biraz sonra yeniden dene. | Too many tries. Try again a little later. | Zu viele Versuche. Versuche es später. | Trop d'essais. Réessayez plus tard. | Demasiados intentos. Prueba más tarde.
com.no.signin | Yeniden giriş yapman gerekiyor. | You need to sign in again. | Du musst dich neu anmelden. | Vous devez vous reconnecter. | Tienes que iniciar sesión de nuevo.
com.no.missing | Bu paylaşım artık yok. | This is no longer there. | Das gibt es nicht mehr. | Ce partage n'existe plus. | Esto ya no existe.
com.no.size | Fotoğraf çok büyük. | The photo is too large. | Das Foto ist zu groß. | La photo est trop lourde. | La foto es demasiado grande.
com.no.photo | Bu fotoğraf okunamadı. | This photo could not be read. | Das Foto war nicht lesbar. | Photo illisible. | No se pudo leer la foto.
com.no.long | Metin çok uzun. | The text is too long. | Der Text ist zu lang. | Le texte est trop long. | El texto es demasiado largo.
com.no.empty | Boş gönderilemez. | This cannot be empty. | Das darf nicht leer sein. | Ce champ ne peut pas être vide. | No puede estar vacío.
com.no.forbidden | Bunun için iznin yok. | You are not allowed to do that. | Dafür fehlt dir die Berechtigung. | Vous n'avez pas le droit de faire cela. | No tienes permiso para eso.
mob.more | Diğer | More | Mehr | Plus | Más
mob.add.meal | Yemek ekle | Add a meal | Mahlzeit hinzufügen | Ajouter un repas | Añadir comida
mob.day | Hangi gün? | Which day? | Welcher Tag? | Quel jour ? | ¿Qué día?
mob.backup | Yedek al | Back up | Sichern | Sauvegarder | Hacer copia
mob.backup.where | Yedek kaydedildi: {name} | Backup saved: {name} | Sicherung gespeichert: {name} | Sauvegarde enregistrée : {name} | Copia guardada: {name}
mob.restore | Yedekten yükle | Restore a backup | Sicherung einspielen | Restaurer | Restaurar copia
mob.restore.hint | Bilgisayardaki Sofra'nın yedeğini main.py dosyasının yanına kopyala, burada görünür. | Copy a backup from Sofra on your computer next to main.py and it appears here. | Kopiere eine Sicherung vom Computer neben main.py, dann erscheint sie hier. | Copiez une sauvegarde de l'ordinateur à côté de main.py, elle apparaît ici. | Copia una copia de seguridad del ordenador junto a main.py y aparecerá aquí.
mob.separate | Telefon ve bilgisayar ayrı kayıt tutar. Veriler Pydroid'in içindedir, Pydroid silinirse onlar da gider. | Phone and computer keep separate data. It lives inside Pydroid and goes when Pydroid is removed. | Handy und Computer speichern getrennt. Die Daten liegen in Pydroid und verschwinden mit ihm. | Le téléphone et l'ordinateur ont des données séparées, dans Pydroid ; elles disparaissent avec lui. | El teléfono y el ordenador guardan datos separados, dentro de Pydroid; se pierden si lo quitas.
mob.sure | Emin misin? | Are you sure? | Sicher? | Êtes-vous sûr ? | ¿Seguro?
mob.used | Bitti | Used up | Verbraucht | Terminé | Terminado
mob.done.items | Alındı | Bought | Gekauft | Acheté | Comprado
set.language | Dil | Language | Sprache | Langue | Idioma
set.theme | Görünüm | Appearance | Darstellung | Apparence | Apariencia
theme.light | Açık | Light | Hell | Clair | Claro
theme.dark | Koyu | Dark | Dunkel | Sombre | Oscuro
theme.system | Bilgisayarla aynı | Same as computer | Wie das System | Comme l'ordinateur | Igual que el equipo
set.units | Ölçüler | Units | Maßeinheiten | Unités | Unidades
set.data | Verilerin | Your data | Deine Daten | Vos données | Tus datos
set.data.where | Tariflerin ve kayıtların bu klasörde durur: | Your recipes and records are kept in: | Deine Rezepte und Einträge liegen in: | Vos recettes et données sont dans : | Tus recetas y datos están en:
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
                texts[code][key] = cell.replace("¶", "\n")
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


def kind_name(kind: str) -> str:
    """A shelf of TheMealDB in the current language."""
    return TEXTS[language].get(f"kind.{kind.lower()}", kind)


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
