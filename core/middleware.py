from django.utils.cache import add_never_cache_headers


def sem_cache_para_logados(get_response):
    """Páginas de quem está logado mudam a todo momento (Board, colunas, membros): o navegador não deve
    guardar cópia, senão o botão Voltar mostra uma versão velha da página."""
    def middleware(request):
        response = get_response(request)
        if request.user.is_authenticated and 'Cache-Control' not in response:
            add_never_cache_headers(response)
        return response
    return middleware
