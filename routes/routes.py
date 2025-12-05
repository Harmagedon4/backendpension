from flask import Blueprint
from controllers.generatePdf import PdfController

# Blueprint pour les routes des lots (batches)

routes = Blueprint("routes", __name__)

@routes.route('/generate_receipt', methods=['POST'])
def generate_receipt():
    return PdfController.generate_receipt()