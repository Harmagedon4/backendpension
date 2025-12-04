from flask import Flask, Blueprint, request, jsonify
from config import Config
from flask_cors import CORS
from groq import Groq
import uuid
from datetime import datetime
from openpyxl import load_workbook
import io
from models.batch_model import Batch
from models.pensioner_model import Pensioner

# Configuration des clients AI
class FileToJsonController:
    # Configuration du client Groq
    client2 = Groq(api_key=Config.api_key)

    @staticmethod
    def generate_unique_id():
        """Génère un unique_id au format BN-YYYY-XXXXX."""
        return f"BN-{datetime.now().year}-{str(uuid.uuid4())[:5]}"

    @staticmethod
    def extract_text_from_file(file):
        """Extrait le texte brut du fichier comme si c'était un PDF (tout le contenu textuel)."""
        try:
            if file.filename.endswith('.csv'):
                # Pour CSV : lire comme texte brut
                content = file.read().decode('utf-8', errors='replace')  # Remplacer les caractères invalides
                return content
            elif file.filename.endswith(('.xlsx', '.xls')):
                # Pour Excel : utiliser openpyxl pour extraire tout le texte des cellules
                workbook = load_workbook(io.BytesIO(file.read()), read_only=True, data_only=True)
                ws = workbook.active  # Prendre la première feuille
                text_parts = []
                for row in ws.iter_rows(values_only=True):
                    row_text = ' | '.join([str(cell) if cell is not None else '' for cell in row])
                    if row_text.strip():
                        text_parts.append(row_text)
                return '\n'.join(text_parts)
            else:
                raise ValueError("Type de fichier non supporté.")
        except Exception as e:
            # Fallback : essayer latin1 pour décodage
            if file.filename.endswith('.csv'):
                content = file.read().decode('latin1', errors='replace')
                return content
            raise e

    @staticmethod
    def extract_and_process_file():
        """
        Endpoint pour uploader un fichier, extraire son contenu textuel brut (comme un PDF),
        et l'envoyer à l'IA pour le convertir en JSON structuré.
        Ensuite, enregistre un nouveau Batch et les Pensioners associés.
        """
        try:
            print("ok")
            # Vérifier si un fichier est uploadé
            if 'file' not in request.files:
                return jsonify({"error": "Aucun fichier fourni"}), 400

            file = request.files['file']
            if file.filename == '':
                return jsonify({"error": "Fichier vide"}), 400

            # Réinitialiser le pointeur du fichier pour lecture multiple si nécessaire
            file.seek(0)

            # Extraire le texte brut du fichier
            extracted_text = FileToJsonController.extract_text_from_file(file)

            if not extracted_text.strip():
                return jsonify({"error": "Le fichier ne contient pas de texte valide."}), 400

            # Prompt pour l'IA : Convertir les données extraites en JSON structuré
            # Adapter le prompt selon le contexte (ex: pensioners avec champs spécifiques)
            prompt = (
                "Tu es un assistant IA spécialisé dans l'extraction et la structuration de données. "
                "Voici des données extraites d'un fichier CSV/Excel sous forme de texte brut (comme un PDF) :\n\n"
                f"{extracted_text}\n\n"
                "Analyse ce texte et identifie les lignes de données (probablement séparées par des pipes | ou des virgules). "
                "Convertis-les en un tableau JSON valide représentant des pensionnaires. "
                "Les champs attendus sont : first_name, last_name, msisdn, amount, currency (défaut XOF), comment. "
                "Si les données ne correspondent pas exactement, mappe-les logiquement (ex: nom complet -> first_name et last_name). "
                "Retourne UNIQUEMENT un JSON array d'objets, sans texte supplémentaire. Exemple de structure :\n"
                "[{\"first_name\": \"John\", \"last_name\": \"Doe\", \"msisdn\": \"+22912345678\", \"amount\": 85000.00, \"currency\": \"XOF\", \"comment\": \"Paiement mensuel\"}]"
            )

            # Envoi de la requête à Groq pour générer le JSON
            chat_completion = FileToJsonController.client2.chat.completions.create(
                messages=[{"role": "user", "content": prompt}],
                model="llama-3.3-70b-versatile",
            )

            # Vérification que la réponse contient bien du contenu
            response_text = chat_completion.choices[0].message.content.strip()
            print("Response from Groq:", response_text)

            print("---------------------------------------------------------------")

            # Essayer de parser la réponse comme JSON
            import json
            try:
                json_data = json.loads(response_text)
                # Vérifier que c'est un array
                if not isinstance(json_data, list):
                    raise ValueError("La réponse n'est pas un array JSON")

                if not json_data:
                    return jsonify({"error": "Aucune donnée extraite du fichier."}), 400

                # Calculer total_amount et total_payments pour le Batch
                total_amount = sum(float(p.get('amount', 0)) for p in json_data)
                total_payments = len(json_data)
                success_rate = 0.00  # Initialement 0, sera mis à jour après traitement

                # Créer un nouveau Batch
                batch_code = f"BATCH-{datetime.now().strftime('%Y-%m')}-{str(uuid.uuid4())[:4].upper()}"
                batch_initiated_by = "Système - Upload Automatique"  # Ou extraire de l'auth si disponible
                batch_id = Batch.create(
                    batch_code=batch_code,
                    total_amount=total_amount,
                    total_payments=total_payments,
                    initiated_by=batch_initiated_by,
                    status='pending',
                    success_rate=success_rate
                )

                if not batch_id:
                    raise Exception("Échec de la création du Batch")

                # Créer les Pensioners et les associer au Batch
                pensioner_ids = []
                for p in json_data:
                    # Mapper les champs si nécessaire
                    first_name = p.get('first_name', '').strip()
                    last_name = p.get('last_name', '').strip()
                    msisdn = p.get('msisdn', '').strip()
                    amount = float(p.get('amount', 0))
                    currency = p.get('currency', 'XOF')
                    comment = p.get('comment', '').strip()

                    # Générer unique_id si pas présent
                    unique_id = p.get('unique_id') or FileToJsonController.generate_unique_id()

                    pensioner_id = Pensioner.create(
                        unique_id=unique_id,
                        first_name=first_name,
                        last_name=last_name,
                        msisdn=msisdn,
                        amount=amount,
                        currency=currency,
                        comment=comment,
                        status='pending',
                        home_transaction_id=None,  # À remplir après paiement
                        batch_id=batch_id
                    )

                    if pensioner_id:
                        pensioner_ids.append(pensioner_id)
                    else:
                        print(f"Warning: Échec création pensioner pour {unique_id}")

                # Mettre à jour le Batch avec le nombre de pensioners créés (si différent)
                if len(pensioner_ids) != total_payments:
                    Batch.update(batch_id, total_payments=len(pensioner_ids))

                return jsonify({
                    "message": "Fichier traité, Batch et Pensioners créés avec succès",
                    "extracted_text_preview": extracted_text[:500] + "..." if len(extracted_text) > 500 else extracted_text,
                    "generated_json": json_data,  # Optionnel : inclure pour debug
                    "batch": {
                        "id": batch_id,
                        "batch_code": batch_code,
                        "total_amount": total_amount,
                        "total_payments": len(pensioner_ids),
                        "pensioner_ids": pensioner_ids[:10]  # Limiter pour la réponse
                    }
                }), 201

            except (json.JSONDecodeError, ValueError) as e:
                return jsonify({
                    "error": f"Erreur lors du parsing JSON de la réponse IA : {str(e)}",
                    "raw_response": response_text
                }), 500

        except Exception as e:
            return jsonify({"error": f"Une erreur s'est produite lors du traitement : {str(e)}"}), 500
