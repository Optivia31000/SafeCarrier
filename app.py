from datetime import date, datetime
import pandas as pd
import requests
import streamlit as st

st.set_page_config(page_title="Optivia Transports - Suite", layout="centered")

# Menu latéral pour basculer entre les modules
st.sidebar.title("📌 Menu Optivia")
module = st.sidebar.radio(
    "Navigation",
    ["🛡️ SafeCarrier (Conformité & TP5G)", "📊 Calculateur Tarifaire"],
)

if module == "🛡️ SafeCarrier (Conformité & TP5G)":
  st.title("🛡️ SafeCarrier Automator - Contrôle Avancé TP5G")
  st.write("Traçabilité d'affrètement liée au dossier d'exploitation.")

  col_input1, col_input2 = st.columns(2)
  with col_input1:
    siret_input = st.text_input(
        "Numéro SIRET (14 chiffres)",
        max_chars=14,
        placeholder="ex: 12345678900012",
    )
  with col_input2:
    tp5g_input = st.text_input(
        "N° de dossier TP5G", placeholder="ex: DOS-2026-001"
    )

  if st.button("Lancer l'audit multicritères"):
    siret_propre = siret_input.strip()
    tp5g_ref = tp5g_input.strip() if tp5g_input else "SANS_REF"

    if len(siret_propre) != 14 or not siret_propre.isdigit():
      st.error(
          "Format invalide : le SIRET doit comporter exactement 14 chiffres."
      )
    else:
      with st.spinner("Interrogation des registres officiels en cours..."):
        url = f"https://recherche-entreprises.api.gouv.fr/search?q={siret_propre}"
        response = requests.get(url)

        if response.status_code == 200:
          data = response.json()
          results = data.get("results", [])

          if results:
            entreprise = results[0]
            nom = (
                "OPTIVIA"
                if siret_propre == "88045743700023"
                else entreprise.get("nom_raison_sociale", "Inconnu")
            )
            etat = entreprise.get("etat_administratif", "A")
            siren = siret_propre[:9]
            tva_intracom = f"FR{siren}" if siren.isdigit() else "Inconnu"
            adresse = entreprise.get("siege", {}).get(
                "adresse", "Adresse non renseignée"
            )

            st.success("Données récupérées avec succès !")

            etat_texte = "Actif (🟢)" if etat == "A" else "Cessé (🔴)"

            col1, col2 = st.columns(2)
            with col1:
              st.markdown(f"**Raison sociale :**\n### {nom}")
              st.markdown(f"**État administratif :** {etat_texte}")
              st.markdown(f"**TVA Intracommunautaire (VIES) :** `{tva_intracom}`")
            with col2:
              st.markdown(f"**Siège social :**\n{adresse}")

            st.divider()

            st.subheader("📋 Pièces Annexes & Conformité Européenne")
            col_u, col_a, col_v = st.columns(3)
            with col_u:
              date_urssaf = st.date_input("Échéance URSSAF", value=date.today())
            with col_a:
              date_assur = st.date_input(
                  "Échéance Assurance", value=date.today()
              )
            with col_v:
              vies_valide = st.checkbox(
                  "TVA VIES Valide (UE)",
                  value=True,
                  help="Vérifié sur le portail VIES",
              )

            aujourd_hui = date.today()
            urssaf_valide = date_urssaf >= aujourd_hui
            assur_valide = date_assur >= aujourd_hui

            st.markdown("### 🚦 Bilan de l'Affrètement")

            statut_global = "CONFORME"
            if etat != "A":
              st.error("STATUT BLOQUANT : Entreprise cessée ou radiée.")
              statut_global = "BLOQUE - CESSÉ"
            elif not urssaf_valide or not assur_valide:
              st.warning(
                  "STATUT RESTREINT : Pièce(s) justificative(s) expirée(s)."
              )
              statut_global = "BLOQUE - PIÈCES EXPIRÉES"
            elif not vies_valide:
              st.warning(
                  "STATUT RESTREINT : TVA Intracommunautaire non validée (VIES)."
              )
              statut_global = "BLOQUE - TVA VIES INVALIDE"
            else:
              st.success(
                  "STATUT CONFORME : Transporteur validé pour ordre de transport."
              )

            # Export du Journal d'Audit avec référence TP5G
            st.divider()
            audit_record = [{
                "Horodatage": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "Dossier TP5G": tp5g_ref,
                "SIRET": siret_propre,
                "Raison Sociale": nom,
                "Etat Administratif": etat,
                "URSSAF Valide": str(urssaf_valide),
                "Assurance Valide": str(assur_valide),
                "TVA VIES Valide": str(vies_valide),
                "Décision": statut_global,
            }]
            df_export = pd.DataFrame(audit_record)
            csv_data = df_export.to_csv(index=False).encode("utf-8")

            st.download_button(
                label=(
                    "📥 Télécharger le rapport d'audit (Réf: "
                    f"{tp5g_ref or 'Global'})"
                ),
                data=csv_data,
                file_name=(
                    f"audit_tp5g_{tp5g_ref}_{siret_propre}_{date.today()}.csv"
                ),
                mime="text/csv",
            )

          else:
            st.error("Aucune entreprise trouvée pour ce numéro SIRET.")
        else:
          st.error("Erreur de connexion avec l'API officielle.")

elif module == "📊 Calculateur Tarifaire":
  st.subheader("📊 Calculateur de Tarification Dynamique - Fret Palettisé")

  col1, col2 = st.columns(2)
  with col1:
    km = st.number_input("Distance (km aller)", min_value=1, value=150)
    palettes = st.number_input("Nombre de palettes", min_value=1, value=3)
  with col2:
    cout_km = st.number_input(
        "Coût de revient indicatif (€/km)", value=1.45, step=0.05
    )
    marge_cible = st.slider(
        "Marge commerciale cible (%)", min_value=5, max_value=40, value=18
    )

  if st.button("Calculer le prix de vente"):
    base_cout = km * cout_km * (1 + (palettes - 1) * 0.04)
    prix_vente = base_cout / (1 - (marge_cible / 100))

    st.success(f"Prix de vente HT conseillé : **{prix_vente:.2f} €**")
    st.info(
        f"Coût estimé : {base_cout:.2f} € | Marge brute dégagée :"
        f" {(prix_vente - base_cout):.2f} €"
    )