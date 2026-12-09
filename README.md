# Škoda (MyŠkoda Public API) — Home Assistant custom integration

[Français](#français) · [English](#english)

Custom integration for [Home Assistant](https://www.home-assistant.io/) that connects your
Škoda vehicle (Enyaq, Elroq, Octavia iV, Superb iV…) through the **official MyŠkoda Public API**
(`public.api.connect.skoda-auto.cz`), with a personal API key: no MyŠkoda username or password
stored in Home Assistant.

Intégration personnalisée pour [Home Assistant](https://www.home-assistant.io/) qui connecte
votre véhicule Škoda via l'**API publique officielle MyŠkoda**, avec une clé d'API personnelle :
aucun identifiant ni mot de passe MyŠkoda n'est stocké dans Home Assistant.

> ⚠️ Projet personnel, non affilié à Škoda Auto ni à Home Assistant. /
> Personal project, not affiliated with Škoda Auto or Home Assistant.

---

## Français

### Fonctionnalités

| Type | Entités |
|---|---|
| Capteurs | Niveau de batterie (%), autonomie électrique (km), puissance de charge (kW), temps restant avant charge complète, état de charge, limite de charge configurée, kilométrage, état de la climatisation, état du chauffage auxiliaire |
| Capteurs binaires (lecture seule) | Déverrouillé, fenêtres ouvertes, en charge, chauffage vitre avant / arrière |
| Interrupteurs | Charge (démarrer/arrêter), climatisation, chauffage auxiliaire (nécessite le S-PIN) |
| Nombres | Limite de charge (50–100 %, pas de 10), température cible de la climatisation (16–30 °C) |
| Boutons | Démarrer / arrêter la ventilation active, rafraîchir les données |
| Traceur | Position de stationnement (GPS + adresse) |

Limites connues :
- L'API ne permet **pas** de verrouiller/déverrouiller le véhicule : l'état de verrouillage est en lecture seule.
- Le chauffage des vitres n'est pas pilotable (statut uniquement).
- Selon le modèle et le marché, certaines données peuvent être absentes : les entités correspondantes restent « inconnues ».
- Les noms d'entités sont actuellement en français.
- Mise à jour depuis la 0.1.0 : les entity_id existants ne changent pas. Renommez l'appareil dans HA (Paramètres → Appareils) et acceptez de renommer aussi les entités.

### Prérequis

- Un véhicule Škoda avec un abonnement MyŠkoda Connect actif.
- Une **clé d'API MyŠkoda** générée pour ce véhicule sur [go.skoda.eu/api-keys](https://go.skoda.eu/api-keys).
  La clé est liée au(x) véhicule(s) choisi(s) et **expire** : il faudra en générer une nouvelle et reconfigurer l'intégration.
- Le **VIN** du véhicule (17 caractères, visible dans l'appli MyŠkoda ou sur la carte grise).
- Optionnel : le **S-PIN**, uniquement pour démarrer le chauffage auxiliaire.

### Comment installer

L'intégration n'est pas (encore) disponible dans HACS : l'installation est manuelle.

1. Copiez le contenu de ce dépôt dans le dossier `custom_components/skoda_myapi/` de votre configuration Home Assistant
   (le dossier qui contient `configuration.yaml`). Le plus simple :
   ```bash
   cd /chemin/vers/config/custom_components
   git clone https://github.com/lkuuluF24/skoda_myapi.git skoda_myapi
   ```
   Ou téléchargez le ZIP (« Code → Download ZIP ») et décompressez-le dans `custom_components/skoda_myapi/`.
   Vous devez obtenir `custom_components/skoda_myapi/manifest.json`.
2. Redémarrez Home Assistant.
3. Allez dans **Paramètres → Appareils et services → Ajouter une intégration**, cherchez **« Skoda (MyŠkoda Public API) »**.
4. Saisissez un **nom de véhicule** (ex. « Elroq »), le VIN et la clé d'API.
   Le nom sert à nommer l'appareil et ses entités : `sensor.elroq_niveau_de_batterie`, `button.elroq_rafraichir_les_donnees`…
5. (Optionnel) Dans les **options** de l'intégration : réglez l'intervalle de rafraîchissement (60 à 3600 s, 300 s par défaut) et le S-PIN.

**Plusieurs véhicules** : ajoutez l'intégration une fois par véhicule, chacun avec son VIN et un nom différent.

Mise à jour : `git pull` dans `custom_components/skoda_myapi/` (ou remplacez les fichiers), puis redémarrez Home Assistant.

### Remarques

- Les commandes (charge, climatisation…) sont acceptées par l'API puis exécutées par le véhicule :
  l'état peut mettre quelques dizaines de secondes à se mettre à jour.
- L'API applique une limite de requêtes : évitez un intervalle de rafraîchissement trop court.
- Supprimer l'intégration ne révoque pas la clé d'API : faites-le sur [go.skoda.eu/api-keys](https://go.skoda.eu/api-keys).

---

## English

### Features

| Type | Entities |
|---|---|
| Sensors | Battery level (%), electric range (km), charging power (kW), time to full charge, charging state, configured charge limit, odometer, air-conditioning state, auxiliary heating state |
| Binary sensors (read-only) | Unlocked, windows open, charging, front / rear window heating |
| Switches | Charging (start/stop), air conditioning, auxiliary heating (requires the S-PIN) |
| Numbers | Charge limit (50–100 %, steps of 10), air-conditioning target temperature (16–30 °C) |
| Buttons | Start / stop active ventilation, refresh data |
| Device tracker | Parking position (GPS + address) |

Known limitations:
- The API does **not** allow locking/unlocking the car: lock state is read-only.
- Window heating cannot be controlled (status only).
- Depending on model and market, some data may be missing: those entities stay "unknown".
- Entity names are currently in French.
- Upgrading from 0.1.0: existing entity IDs are kept. Rename the device in HA (Settings → Devices) and accept renaming its entities too.

### Requirements

- A Škoda vehicle with an active MyŠkoda Connect subscription.
- A **MyŠkoda API key** generated for this vehicle at [go.skoda.eu/api-keys](https://go.skoda.eu/api-keys).
  The key is tied to the selected vehicle(s) and **expires**: you will need to create a new one and reconfigure the integration.
- The vehicle **VIN** (17 characters, shown in the MyŠkoda app or on the registration document).
- Optional: the **S-PIN**, only needed to start auxiliary heating.

### How to install

The integration is not (yet) available in HACS: installation is manual.

1. Copy the content of this repository into `custom_components/skoda_myapi/` inside your Home Assistant
   configuration folder (the one containing `configuration.yaml`). Easiest way:
   ```bash
   cd /path/to/config/custom_components
   git clone https://github.com/lkuuluF24/skoda_myapi.git skoda_myapi
   ```
   Or download the ZIP ("Code → Download ZIP") and extract it into `custom_components/skoda_myapi/`.
   You should end up with `custom_components/skoda_myapi/manifest.json`.
2. Restart Home Assistant.
3. Go to **Settings → Devices & services → Add integration** and search for **"Skoda (MyŠkoda Public API)"**.
4. Enter a **vehicle name** (e.g. "Elroq"), the VIN and the API key.
   The name is used for the device and its entities: `sensor.elroq_niveau_de_batterie`, `button.elroq_rafraichir_les_donnees`…
5. (Optional) In the integration **options**: set the refresh interval (60–3600 s, default 300 s) and the S-PIN.

**Several vehicles**: add the integration once per vehicle, each with its own VIN and a different name.

Updating: run `git pull` in `custom_components/skoda_myapi/` (or replace the files), then restart Home Assistant.

### Notes

- Commands (charging, climate…) are accepted by the API and then executed by the car:
  the state may take a few dozen seconds to update.
- The API is rate-limited: avoid a very short refresh interval.
- Removing the integration does not revoke the API key: do it at [go.skoda.eu/api-keys](https://go.skoda.eu/api-keys).

---

Keywords: Home Assistant, Skoda, Škoda, MyŠkoda, MySkoda, Skoda Connect, Enyaq, Elroq, EV, custom component, hass
