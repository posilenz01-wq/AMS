import json

def get_documents_from_request(request, key:str) -> list['Document']:
    """
    Extract uploaded files from request.FILES
    """
    files = []
    documents = request.TENANT_DOCUMENTS.get(key, [])
    # Ensure documents is a list
    if not isinstance(documents, list):
        documents = [documents]
    
    for doc in documents:
        files.append(doc)
    
    return files


def handle_documents_from_request(request, document_key, ids_key: str, data:dict|None = None)-> None|list[str]:
    """
    Handle documents from request and return list of document IDs
    1. No documents in request.FILES and no document IDs in request.data
       -> return None
    2. Documents in request.TENANT_DOCUMENTS but no document IDs in request.data
       -> return list of new document IDs
    3. Documents in request.TENANT_DOCUMENTS and document IDs in request.data
         -> return combined list of document IDs
    4. No documents in request.TENANT_DOCUMENTS but document IDs in request.data
         -> return existing document IDs
    :param request: DRF Request object
    :param document_key: Key to look for documents in request.FILES
    :param ids_key: Key to look for document IDs in request.data
    :return: List of document IDs or None
    """
    # Handle the documents from request object and pass to request payload
    if data is None:
        document_ids:list = request.data.get(ids_key)
    # Handle the data passed explicitly
    elif isinstance(data, str) and data:
        # Form data is passed as json string for subnodes like warranties
        document_ids = None
        try:
            data: list|dict = json.loads(data)
            # when we handle the warranties from the asset api we pass a list of dicts
            if isinstance(data, list) and len(data) > 0:    
                document_ids:list = data[0].get(ids_key)
                
            elif isinstance(data, dict):
                document_ids:list = data.get(ids_key)

        except Exception:
            pass
    
    elif isinstance(data, list):
        # Form data is passed as json string for subnodes like warranties
        document_ids = None
        try:
            # when we handle the warranties from the asset api we pass a list of dicts
            if isinstance(data, list) and len(data) > 0:
                document_ids:list = data[0].get(ids_key)
                
            elif isinstance(data, dict):
                document_ids:list = data.get(ids_key)

        except Exception:
            pass

    else:
        document_ids:list = data.get(ids_key)

    # Special case that if document_ids is a string list like '["id1", "id2"]'
    if isinstance(document_ids, str) and document_ids:
        try:
            document_ids = json.loads(document_ids)
        except json.JSONDecodeError:
            document_ids = None

    new_documents = get_documents_from_request(request, document_key)
    
    if document_ids is None:
        # only add document_ids to request data if there are any documents
        # to avoid overwriting with empty list in serializer
        if not new_documents:
            return None
        document_ids = []
        document_ids.extend([str(doc.id) for doc in new_documents])
        
    else:
        document_ids.extend([str(doc.id) for doc in new_documents])
    
    return document_ids
