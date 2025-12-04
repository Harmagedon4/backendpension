from flask import Blueprint
from controllers.batch_controller import BatchController
from controllers.pensioner_controller import PensionerController
from controllers.filetojson import FileToJsonController

# Blueprint pour les routes des lots (batches)

routes = Blueprint("routes", __name__)


@routes.route('/', methods=['POST'])
def create_batch_route():
    return BatchController.create_batch()

@routes.route('/<int:id>', methods=['PUT'])
def update_batch_route(id):
    # Note: L'ID est passé dans l'URL, mais le controller attend dans le JSON. Adapter si nécessaire.
    return BatchController.update_batch()

@routes.route('/<int:id>', methods=['GET'])
def get_batch_by_id_route(id):
    return BatchController.get_batch_by_id()

@routes.route('/', methods=['GET'])
def get_all_batches_route():
    return BatchController.get_all_batches()

@routes.route('/code', methods=['POST'])
def get_batch_by_code_route():
    return BatchController.get_batch_by_code()

@routes.route('/<int:id>/status', methods=['PUT'])
def update_batch_status_route(id):
    return BatchController.update_batch_status()

@routes.route('/with-pensioners', methods=['GET'])
def get_batch_with_pensioners_route():
    return BatchController.get_batch_with_pensioners()

@routes.route('/<int:id>/success-rate', methods=['PUT'])
def update_batch_success_rate_route(id):
    return BatchController.update_batch_success_rate()

@routes.route('/<int:id>', methods=['DELETE'])
def delete_batch_route(id):
    return BatchController.delete()

@routes.route('/', methods=['POST'])
def create_pensioner_route():
    return PensionerController.create_pensioner()

@routes.route('/<int:id>', methods=['PUT'])
def update_pensioner_route(id):
    return PensionerController.update_pensioner()

@routes.route('/<int:id>', methods=['GET'])
def get_pensioner_by_id_route(id):
    return PensionerController.get_pensioner_by_id()

@routes.route('/', methods=['GET'])
def get_all_pensioners_route():
    return PensionerController.get_all_pensioners()

@routes.route('/unique-id', methods=['POST'])
def get_pensioner_by_unique_id_route():
    return PensionerController.get_pensioner_by_unique_id()

@routes.route('/batch/<int:batch_id>', methods=['GET'])
def get_pensioners_by_batch_id_route(batch_id):
    return PensionerController.get_pensioners_by_batch_id()

@routes.route('/<int:id>/status', methods=['PUT'])
def update_pensioner_status_route(id):
    return PensionerController.update_pensioner_status()

@routes.route('/<int:id>', methods=['DELETE'])
def delete_pensioner_route(id):
    return PensionerController.delete_pensioner()

@routes.route('/process', methods=['POST'])
def process_file_route():
    return FileToJsonController.extract_and_process_file()