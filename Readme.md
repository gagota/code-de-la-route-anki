# Description

Le but du projet est de créer des cartes anki par batch à partir de screenshots de questions de code de la route.

On veut avoir dans la carte, l'image, et les questions, réarrangées de façon à être lisible sur téléphone.



# Roadmap
- [x] 1. ~~Tester les briques essentielles :~~
  - [x] ~~Extraction zones importantes image~~
  - [x] ~~Lecture automatique du texte dans une zone~~
  - [x] ~~Associer facilement chaque image à un type d'agencement des éléments~~
  - [x] ~~Créer des cartes anki par batch avec python~~
- [x] 2. ~~Implémenter une première version du workflow avec :~~
  - [x] ~~Extraction des illustrations~~
  - [x] ~~Selection assistée du type d'agencement des éléments de l'image~~
  - [x] ~~Extraction du texte (questions et réponses)~~
  - [x] ~~Reconnaissance automatique des bonnes réponses~~
  - [x] ~~Création du csv à importer dans anki~~
  - [x] ~~Enregistrement des illustrations dans le dossier media de anki~~
- [x] 3. ~~Créer un style agréables visuellement pour les cartes~~
- [x] 4. ~~Extraire explications audio des réponses des vidéos~~
- [x] 5. ~~Intégrer toutes les vidéos de la chaine youtube code en poche~~
- [x] 6. ~~Nettoyer le code, bien séparer en classes, et supprimer les notebooks~~
- [ ] 7. Réécrire tous les textes en anglais
- [x] 8. ~~Améliorer la construction des timestamps en mettant toute l'interaction dans tkinter~~
- [ ] 9. Améliorer la précision des timestamps
- [ ] 10. Rendre les cartes interactives ?
- [x] 11. ~~Enregistrer les parties d'image et les audios dans un dossier de debug~~
- [x] 12. ~~Inclure les cas où il reconnait "A ..." au lieu de "A. ..."~~
- [x] 13. ~~Couper les images des options pour pas avoir le "A."~~
