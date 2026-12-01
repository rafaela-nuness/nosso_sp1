
import os
from urllib.parse import quote


from django.contrib.auth.hashers import check_password, make_password
from django.conf import settings
from django.http import Http404
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.shortcuts import render, redirect, get_object_or_404
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .moderacao import analisar_comentario

from .models import (
    Noticia,
    Comentario,
    Leitor,
    SolicitacaoJornalista,
    CertificadoSolicitacao,
)


EXTENSOES_FOTO = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
TAMANHO_MAXIMO_FOTO = 5 * 1024 * 1024  # 5 MB

EXTENSOES_CURRICULO = {".pdf", ".doc", ".docx"}
TAMANHO_MAXIMO_CURRICULO = 5 * 1024 * 1024  # 5 MB


# LOGINS TEMPORÁRIOS PARA TESTES
EMAIL_JORNALISTA = "jornalista@nossoSP.com"
SENHA_JORNALISTA = "NossoSP123!"

EMAIL_ADMIN = "admin@teste.com"
SENHA_ADMIN = "admin123"

EMAIL_LEITOR = "leitor@nossoSP.com"
SENHA_LEITOR = "Leitor123!"


# VERIFICAÇÃO DE PERMISSÕES
def usuario_logado(request):
    return request.session.get("usuario_tipo") in [
        "jornalista",
        "administrador",
    ]


def eh_jornalista(request):
    return request.session.get("usuario_tipo") == "jornalista"


def eh_administrador(request):
    return request.session.get("usuario_tipo") == "administrador"


def eh_leitor(request):
    return request.session.get("usuario_tipo") == "leitor"


def redirecionar_painel(request):
    if eh_administrador(request):
        return redirect("administracao")

    return redirect("painel")















#pagina inicial
def home(request):
    from types import SimpleNamespace
    from .modelos_supabase import SupabaseNoticia

    noticias = (
        SupabaseNoticia.objects
        .filter(status="publicado")
        .select_related("categoria")
        .order_by("-data_publicacao")
    )

    publicacoes = [
        SimpleNamespace(
            id=noticia.id,
            titulo=noticia.titulo,
            resumo=noticia.resumo,
            categoria=(
                noticia.categoria.nome
                if noticia.categoria_id
                else "Sem categoria"
            ),
            local=noticia.local,
            regiao=noticia.regiao,
            imagem_url=noticia.imagem,
            data_criacao=noticia.data_publicacao,
        )
        for noticia in noticias
    ]

    return render(
        request,
        "noticias/home.html",
        {"publicacoes": publicacoes},
    )













































def login(request):
    import json
    import urllib.request
    import urllib.error

    from django.conf import settings
    from .modelos_supabase import SupabaseUsuario

    erro = ""

    if request.method == "POST":
        email = request.POST.get("email", "").strip()
        senha = request.POST.get("senha", "")

        if not email or not senha:
            erro = "Preencha o e-mail e a senha."

        else:
            url = (
                settings.SUPABASE_URL.rstrip("/")
                + "/auth/v1/token?grant_type=password"
            )

            dados = json.dumps({
                "email": email,
                "password": senha,
            }).encode("utf-8")

            requisicao = urllib.request.Request(
                url,
                data=dados,
                headers={
                    "apikey": settings.SUPABASE_ANON_KEY,
                    "Content-Type": "application/json",
                },
                method="POST",
            )

            try:
                with urllib.request.urlopen(
                    requisicao,
                    timeout=15
                ) as resposta:
                    resultado = json.loads(
                        resposta.read().decode("utf-8")
                    )

                usuario_auth = resultado.get("user", {})
                usuario_id = usuario_auth.get("id")

                if not usuario_id:
                    erro = "Não foi possível identificar o usuário."

                else:
                    usuario = SupabaseUsuario.objects.filter(
                        id=usuario_id
                    ).first()

                    if not usuario:
                        erro = "Usuário não encontrado no cadastro do portal."

                    else:
                        tipo = usuario.tipo_usuario

                        destinos = {
                            "leitor": "portal_leitor",
                            "jornalista": "painel",
                            "administrador": "administracao",
                        }

                        if tipo not in destinos:
                            erro = "Tipo de usuário não reconhecido."

                        else:
                            request.session.flush()

                            request.session["usuario_tipo"] = tipo
                            request.session["usuario_email"] = usuario.email
                            request.session["usuario_nome"] = usuario.nome

                            return redirect(destinos[tipo])

            except urllib.error.HTTPError:
                erro = "E-mail ou senha incorretos."

            except (urllib.error.URLError, TimeoutError):
                erro = "Não foi possível conectar ao serviço de login."

            except Exception:
                erro = "Ocorreu um erro ao realizar o login."

    return render(
        request,
        "noticias/login.html",
        {"erro": erro}
    )

















































# LOGOUT
def logout(request):
    request.session.flush()
    return redirect("login")



































# DETALHES DA NOTÍCIA E COMENTÁRIOS
def noticia(request):
    from types import SimpleNamespace
    from .modelos_supabase import (
        SupabaseNoticia,
        SupabaseComentario,
    )

    publicacao_id = request.GET.get("id", "")

    if not publicacao_id.isdigit():
        raise Http404("Notícia não encontrada.")

    # Busca a notícia diretamente no Supabase
    consulta = SupabaseNoticia.objects.select_related(
        "categoria",
        "autor",
    )

    if not eh_administrador(request):
        consulta = consulta.filter(status="publicado")

    noticia_db = get_object_or_404(
        consulta,
        id=int(publicacao_id),
    )

    # Adapta os campos para manter compatibilidade com o template antigo
    publicacao = SimpleNamespace(
        id=noticia_db.id,
        titulo=noticia_db.titulo,
        resumo=noticia_db.resumo,
        conteudo=noticia_db.conteudo,
        categoria=(
            noticia_db.categoria.nome
            if noticia_db.categoria_id
            else "Sem categoria"
        ),
        local=noticia_db.local,
        bairro=noticia_db.bairro,
        rua=noticia_db.rua,
        regiao=noticia_db.regiao,
        imagem=noticia_db.imagem,
        imagem_url=noticia_db.imagem,
        tags=noticia_db.tags,
        status=noticia_db.status,
        data_criacao=noticia_db.data_publicacao,
        autor=(
            noticia_db.autor.nome
            if noticia_db.autor_id
            else "Redação Nosso SP"
        ),
    )

    erro_comentario = ""

    if request.method == "POST":
        texto = request.POST.get("comentario", "").strip()
        nome = request.session.get("usuario_nome", "").strip()
        email = request.session.get("usuario_email", "").strip()

        if not usuario_logado(request) and not eh_leitor(request):
            erro_comentario = "Entre na sua conta para comentar."

        elif not texto:
            erro_comentario = "Escreva seu comentário."

        else:
            resultado_moderacao = analisar_comentario(texto)

            if resultado_moderacao["bloqueado"]:
                erro_comentario = resultado_moderacao["mensagem"]

            else:
                # A gravação no Supabase depende do UUID do usuário.
                # Não usamos o e-mail como se fosse o UUID.
                from .modelos_supabase import SupabaseUsuario

                usuario_db = SupabaseUsuario.objects.filter(
                    email__iexact=email
                ).first()

                if not usuario_db:
                    erro_comentario = (
                        "Não foi possível identificar sua conta "
                        "no banco de dados."
                    )
                else:
                    SupabaseComentario.objects.create(
                        noticia=noticia_db,
                        usuario=usuario_db,
                        conteudo=texto,
                        status="publicado",
                        data_criacao=timezone.now(),
                    )

                    return redirect(
                        f"/noticia/?id={noticia_db.id}&enviado=1"
                    )





    # Busca comentários publicados e seus respectivos autores
    comentarios_db = (
        SupabaseComentario.objects
        .filter(
            noticia_id=noticia_db.id,
            status="publicado",
        )
        .select_related("usuario")
        .order_by("-data_criacao")
    )

    # Adapta os comentários para o formato esperado pelo template antigo
    comentarios_publicados = [
        SimpleNamespace(
            id=comentario.id,
            nome=(
                comentario.usuario.nome
                if comentario.usuario_id
                else "Leitor"
            ),
            texto=comentario.conteudo,
            data_criacao=comentario.data_criacao,
            autor_email=(
                comentario.usuario.email
                if comentario.usuario_id
                else ""
            ),
        )
        for comentario in comentarios_db
    ]

    favoritos_ids = request.session.get("favoritos", [])

    google_maps_key = getattr(
        settings,
        "GOOGLE_MAPS_API_KEY",
        "",
    )

    if google_maps_key == "COLE_SUA_CHAVE_AQUI":
        google_maps_key = ""

    geoapify_key = getattr(
        settings,
        "GEOAPIFY_API_KEY",
        "",
    )

    return render(
        request,
        "noticias/noticia.html",
        {
            "publicacao": publicacao,
            "comentarios": comentarios_publicados,
            "erro_comentario": erro_comentario,
            "comentario_enviado": request.GET.get("enviado") == "1",
            "google_maps_key": google_maps_key,
            "geoapify_key": geoapify_key,
            "leitor_conectado": eh_leitor(request),
            "pode_comentar": request.session.get("usuario_tipo") in [
                "leitor",
                "jornalista",
                "administrador",
            ],
            "favorita": noticia_db.id in favoritos_ids,
            "nome_leitor": request.session.get("usuario_nome", ""),
        },
    )













































# PAINEL DO JORNALISTA
def painel(request):
    if not usuario_logado(request):
        return redirect("login")

    if eh_administrador(request):
        return redirect("administracao")

    publicacoes = Noticia.objects.filter(
        autor_email=request.session.get("usuario_email")
    ).order_by("-data_criacao")

    return render(
        request,
        "noticias/painel.html",
        {
            "publicacoes": publicacoes,
            "total_publicacoes": publicacoes.count(),
            "total_rascunhos": publicacoes.filter(
                status="rascunho"
            ).count(),
            "total_aguardando": publicacoes.filter(
                status="pendente"
            ).count(),
            "total_aceitas": publicacoes.filter(
                status="publicado"
            ).count(),
            "usuario_tipo": request.session.get("usuario_tipo"),
            "usuario_email": request.session.get("usuario_email"),
        },
    )


def validar_foto(arquivo):
    """Retorna uma mensagem de erro, ou uma string vazia se a foto for válida."""
    extensao = os.path.splitext(arquivo.name)[1].lower()

    if extensao not in EXTENSOES_FOTO:
        return "Envie uma imagem nos formatos JPG, PNG, WEBP ou GIF."

    if arquivo.size > TAMANHO_MAXIMO_FOTO:
        return "A imagem deve ter no máximo 5 MB."

    return ""


# CADASTRAR NOTÍCIA — SOMENTE JORNALISTA
def nova_noticia(request):
    return formulario_noticia(request, None)


# ABRIR E EDITAR RASCUNHO — SOMENTE O JORNALISTA AUTOR
def editar_noticia(request, id):
    if not eh_jornalista(request):
        return (
            redirecionar_painel(request)
            if usuario_logado(request)
            else redirect("login")
        )

    publicacao = get_object_or_404(
        Noticia,
        id=id,
        autor_email=request.session.get("usuario_email", ""),
        status="rascunho",
    )

    return formulario_noticia(request, publicacao)


def formulario_noticia(request, instancia):
    if not eh_jornalista(request):
        return (
            redirecionar_painel(request)
            if usuario_logado(request)
            else redirect("login")
        )

    regioes = Noticia.REGIAO_CHOICES
    erro = ""

    if request.method == "POST":
        status = request.POST.get("status", "rascunho")
        regiao = request.POST.get("regiao", "")

        if status not in ["rascunho", "pendente"]:
            status = (
                "pendente"
                if status == "publicado"
                else "rascunho"
            )

        regioes_validas = [valor for valor, nome in regioes]

        if regiao not in regioes_validas:
            regiao = ""

        foto = request.FILES.get("foto")

        if foto:
            erro = validar_foto(foto)

        if not erro:
            noticia_salva = instancia or Noticia(
                autor_email=request.session.get("usuario_email", "")
            )

            bairro = request.POST.get("bairro", "").strip()
            rua = request.POST.get("rua", "").strip()

            noticia_salva.titulo = request.POST.get(
                "titulo", ""
            ).strip()

            noticia_salva.resumo = request.POST.get(
                "resumo", ""
            ).strip()

            noticia_salva.categoria = request.POST.get(
                "categoria", ""
            ).strip()

            noticia_salva.bairro = bairro
            noticia_salva.rua = rua

            noticia_salva.local = ", ".join(
                parte for parte in [rua, bairro] if parte
            )[:150]

            noticia_salva.regiao = regiao

            noticia_salva.imagem = request.POST.get(
                "imagem", ""
            ).strip()

            noticia_salva.conteudo = request.POST.get(
                "conteudo", ""
            ).strip()

            noticia_salva.tags = request.POST.get(
                "tags", ""
            ).strip()

            noticia_salva.status = status

            if foto:
                noticia_salva.foto = foto

            noticia_salva.save()

            return redirect("painel")

    return render(
        request,
        "noticias/nova_noticia.html",
        {
            "regioes": regioes,
            "erro": erro,
            "dados": (
                request.POST
                if request.method == "POST"
                else instancia
            ),
            "editando": instancia,
        },
    )


# EXCLUIR NOTÍCIA — SOMENTE ADMINISTRADOR
@require_POST
def excluir_noticia(request, id):
    if not eh_administrador(request):
        return (
            redirecionar_painel(request)
            if usuario_logado(request)
            else redirect("login")
        )

    publicacao = get_object_or_404(Noticia, id=id)
    publicacao.delete()

    return redirect("administracao")


# APROVAR OU NEGAR NOTÍCIA — SOMENTE ADMINISTRADOR
@require_POST
def moderar_noticia(request, id, acao):
    if not eh_administrador(request):
        return (
            redirecionar_painel(request)
            if usuario_logado(request)
            else redirect("login")
        )

    publicacao = get_object_or_404(Noticia, id=id)

    if acao == "aprovar":
        publicacao.status = "publicado"
        publicacao.save()

    elif acao == "negar":
        publicacao.status = "negado"
        publicacao.save()

    return redirect("/administracao/#aprovar")































# EXPLORAR NOTÍCIAS — ACESSO PÚBLICO
def explorar(request):
    from types import SimpleNamespace
    from .modelos_supabase import SupabaseNoticia

    noticias_banco = SupabaseNoticia.objects.filter(
        status="publicado"
    ).select_related(
        "categoria", "autor"
    ).order_by("-data_publicacao")

    publicacoes = []

    for noticia in noticias_banco:
        publicacoes.append(
            SimpleNamespace(
                id=noticia.id,
                titulo=noticia.titulo,
                resumo=noticia.resumo,
                categoria=(
                    noticia.categoria.nome
                    if noticia.categoria else ""
                ),
                local=noticia.local,
                bairro=noticia.bairro,
                rua=noticia.rua,
                regiao=noticia.regiao,
                imagem_url=noticia.imagem,
                conteudo=noticia.conteudo,
                tags=noticia.tags,
                status=noticia.status,
                data_criacao=noticia.data_publicacao,
                autor_email=(
                    noticia.autor.email
                    if noticia.autor else ""
                ),
            )
        )

    return render(
        request,
        "noticias/explorar.html",
        {"publicacoes": publicacoes},
    )
































# PUBLICAÇÕES — JORNALISTA
def minhas_publicacoes(request):
    if not eh_jornalista(request):
        return (
            redirecionar_painel(request)
            if usuario_logado(request)
            else redirect("login")
        )

    publicacoes = Noticia.objects.filter(
        autor_email=request.session.get("usuario_email")
    ).order_by("-data_criacao")

    return render(
        request,
        "noticias/minhas_publicacoes.html",
        {
            "publicacoes": publicacoes,
            "total_publicacoes": publicacoes.count(),
            "total_publicadas": publicacoes.filter(
                status="publicado"
            ).count(),
            "total_aguardando": publicacoes.filter(
                status="pendente"
            ).count(),
            "total_rascunhos": publicacoes.filter(
                status="rascunho"
            ).count(),
            "usuario_email": request.session.get("usuario_email"),
        },
    )


# PAINEL DO ADMINISTRADOR
def administracao(request):
    if not eh_administrador(request):
        return (
            redirecionar_painel(request)
            if usuario_logado(request)
            else redirect("login")
        )

    publicacoes = Noticia.objects.exclude(
        status="rascunho"
    ).order_by("-data_criacao")

    pendentes = publicacoes.filter(status="pendente")

    solicitacoes = SolicitacaoJornalista.objects.select_related(
        "leitor"
    ).prefetch_related(
        "certificados"
    ).order_by("-data_criacao")

    solicitacoes_abertas = solicitacoes.filter(
        status__in=["pendente", "entrevista"]
    )

    return render(
        request,
        "noticias/administracao.html",
        {
            "publicacoes": publicacoes,
            "pendentes": pendentes,
            "solicitacoes": solicitacoes,
            "total_solicitacoes": solicitacoes_abertas.count(),
            "total_aceitas": publicacoes.filter(
                status="publicado"
            ).count(),
            "total_negadas": publicacoes.filter(
                status="negado"
            ).count(),
            "total_pendentes": pendentes.count(),
            "usuario_email": request.session.get("usuario_email"),
        },
    )













































# CADASTRO DE LEITORES
def cadastro_leitor(request):
    import json
    import urllib.request
    import urllib.error

    from django.conf import settings
    from django.utils import timezone

    from .modelos_supabase import SupabaseUsuario

    erro = ""
    sucesso = ""
    dados = {}

    if request.method == "POST":
        nome = request.POST.get("nome", "").strip()
        email = request.POST.get("email", "").strip().lower()
        senha = request.POST.get("senha", "")
        confirmar = request.POST.get("confirmar", "")

        dados = {
            "nome": nome,
            "email": email,
        }

        # VALIDAÇÃO DOS CAMPOS
        if not nome or not email or not senha:
            erro = "Preencha todos os campos."

        elif len(nome) > 100:
            erro = "O nome deve ter no máximo 100 caracteres."

        elif len(senha) < 6:
            erro = "A senha deve ter pelo menos 6 caracteres."

        elif senha != confirmar:
            erro = "As senhas não coincidem."

        elif SupabaseUsuario.objects.filter(
            email__iexact=email
        ).exists():
            erro = "Já existe uma conta com este e-mail."

        else:
            url = (
                settings.SUPABASE_URL.rstrip("/")
                + "/auth/v1/signup"
            )

            dados_auth = json.dumps({
                "email": email,
                "password": senha,
                "data": {
                    "nome": nome,
                },
            }).encode("utf-8")

            requisicao = urllib.request.Request(
                url,
                data=dados_auth,
                headers={
                    "apikey": settings.SUPABASE_ANON_KEY,
                    "Content-Type": "application/json",
                },
                method="POST",
            )

            try:
                # ENVIA O CADASTRO PARA O SUPABASE AUTH
                with urllib.request.urlopen(
                    requisicao,
                    timeout=15
                ) as resposta:
                    resultado = json.loads(
                        resposta.read().decode("utf-8")
                    )

                usuario_auth = resultado.get("user") or {}
                usuario_id = usuario_auth.get("id")

                if not usuario_id:
                    erro = "Não foi possível concluir o cadastro."

                else:
                    # CRIA OU RECUPERA O PERFIL NA TABELA USUARIOS
                    usuario, criado = SupabaseUsuario.objects.get_or_create(
                        id=usuario_id,
                        defaults={
                            "nome": nome,
                            "email": email,
                            "tipo_usuario": "leitor",
                            "foto_perfil": "",
                            "data_cadastro": timezone.now(),
                        },
                    )

                    # SE O PERFIL JÁ EXISTIR, ATUALIZA OS DADOS
                    if not criado:
                        usuario.nome = nome
                        usuario.email = email
                        usuario.save(
                            update_fields=["nome", "email"]
                        )

                    # SE O SUPABASE LIBEROU A SESSÃO
                    if resultado.get("access_token"):
                        request.session.flush()

                        request.session["usuario_tipo"] = "leitor"
                        request.session["usuario_email"] = usuario.email
                        request.session["usuario_nome"] = usuario.nome

                        return redirect("home")

                    # SE PRECISAR CONFIRMAR O E-MAIL
                    else:
                        sucesso = (
                            "Cadastro criado com sucesso! "
                            "Verifique seu e-mail para confirmar "
                            "sua conta antes de entrar."
                        )

            except urllib.error.HTTPError as e:
                erro = (
                    "Não foi possível realizar o cadastro. "
                    "Verifique os dados ou tente outro e-mail."
                )

            except (urllib.error.URLError, TimeoutError):
                erro = (
                    "Não foi possível conectar ao serviço de cadastro."
                )

            except Exception:
                erro = "Ocorreu um erro ao realizar o cadastro."

    return render(
        request,
        "noticias/cadastro_leitor.html",
        {
            "erro": erro,
            "sucesso": sucesso,
            "dados": dados,
        },
    )






















# PORTAL DO LEITOR
def portal_leitor(request):
    from types import SimpleNamespace

    from .modelos_supabase import (
        SupabaseUsuario,
        SupabaseNoticia,
        SupabaseComentario,
        SupabaseSolicitacaoJornalista,
    )

    if not eh_leitor(request):
        return redirect("login")

    email = request.session.get("usuario_email", "")

    # Busca o usuário no Supabase
    leitor = SupabaseUsuario.objects.filter(
        email__iexact=email
    ).first()

    # Se for jornalista, redireciona para o painel
    if leitor and leitor.tipo_usuario == "jornalista":
        request.session["usuario_tipo"] = "jornalista"
        return redirect("painel")

    # Busca a solicitação de jornalista
    solicitacao = None

    if leitor:
        solicitacao = SupabaseSolicitacaoJornalista.objects.filter(
            leitor=leitor
        ).order_by("-data_criacao").first()

    # Favoritos mantidos na sessão
    favoritos_ids = request.session.get("favoritos", [])

    noticias_banco = SupabaseNoticia.objects.filter(
        id__in=favoritos_ids,
        status="publicado",
    ).select_related(
        "categoria", "autor"
    ).order_by("-data_publicacao")

    noticias_salvas = []

    for noticia in noticias_banco:
        noticias_salvas.append(
            SimpleNamespace(
                id=noticia.id,
                titulo=noticia.titulo,
                resumo=noticia.resumo,
                categoria=(
                    noticia.categoria.nome
                    if noticia.categoria else ""
                ),
                local=noticia.local,
                bairro=noticia.bairro,
                rua=noticia.rua,
                regiao=noticia.regiao,
                imagem_url=noticia.imagem,
                conteudo=noticia.conteudo,
                tags=noticia.tags,
                status=noticia.status,
                data_criacao=noticia.data_publicacao,
                autor_email=(
                    noticia.autor.email
                    if noticia.autor else ""
                ),
            )
        )

    # Busca os comentários feitos pelo leitor
    comentarios_banco = []

    if leitor:
        comentarios_banco = SupabaseComentario.objects.filter(
            usuario=leitor
        ).select_related(
            "noticia"
        ).order_by("-data_criacao")

    meus_comentarios = []

    for comentario in comentarios_banco:
        noticia_relacionada = comentario.noticia

        meus_comentarios.append(
            SimpleNamespace(
                id=comentario.id,
                texto=comentario.conteudo,
                conteudo=comentario.conteudo,
                data_criacao=comentario.data_criacao,
                nome=leitor.nome if leitor else "",
                autor_email=email,
                aprovado=(comentario.status == "publicado"),
                status=comentario.status,
                noticia=SimpleNamespace(
                    id=noticia_relacionada.id,
                    titulo=noticia_relacionada.titulo,
                ),
            )
        )

    regioes = [
        ("Centro", "Centro"),
        ("Zona Leste", "Zona Leste"),
        ("Zona Norte", "Zona Norte"),
        ("Zona Sul", "Zona Sul"),
        ("Zona Oeste", "Zona Oeste"),
    ]

    return render(
        request,
        "noticias/portal_leitor.html",
        {
            "noticias_salvas": noticias_salvas,
            "favoritos_ids": favoritos_ids,
            "usuario_email": email,
            "usuario_nome": request.session.get(
                "usuario_nome", "Leitor"
            ),
            "meus_comentarios": meus_comentarios,
            "conta_cadastrada": leitor is not None,
            "solicitacao": solicitacao,
            "erro_solicitacao": request.GET.get(
                "erro_solicitacao", ""
            ),
            "solicitacao_enviada": (
                request.GET.get("solicitacao") == "1"
            ),
            "regioes": regioes,
        },
    )




















































# PEDIDO PARA VIRAR JORNALISTA — SOMENTE LEITOR
@require_POST
def solicitar_jornalista(request):
    if not eh_leitor(request):
        return redirect("login")

    leitor = Leitor.objects.filter(
        email__iexact=request.session.get("usuario_email", "")
    ).first()

    def voltar_com_erro(mensagem):
        return redirect(
            f"/leitor/?erro_solicitacao={quote(mensagem)}#jornalista"
        )

    if not leitor:
        return voltar_com_erro(
            "Crie uma conta de leitor para enviar sua solicitação."
        )

    if leitor.solicitacoes.filter(
        status__in=["pendente", "entrevista"]
    ).exists():
        return voltar_com_erro(
            "Você já tem uma solicitação em andamento."
        )

    nome_completo = request.POST.get(
        "nome_completo", ""
    ).strip()

    cpf = request.POST.get("cpf", "").strip()
    zona = request.POST.get("zona", "").strip()
    bairro = request.POST.get("bairro", "").strip()
    habilidades = request.POST.get("capacidades", "").strip()
    certificados = request.FILES.getlist("certificados")

    if not nome_completo:
        return voltar_com_erro("Informe seu nome completo.")

    if not cpf_valido(cpf):
        return voltar_com_erro("Informe um CPF válido.")

    if zona not in [
        valor for valor, nome in Noticia.REGIAO_CHOICES
    ]:
        return voltar_com_erro(
            "Escolha a zona onde você mora."
        )

    if not bairro:
        return voltar_com_erro("Informe o bairro onde você mora.")

    if not habilidades:
        return voltar_com_erro("Descreva suas habilidades.")

    if not certificados:
        return voltar_com_erro(
            "Anexe pelo menos uma foto de certificado."
        )

    if len(certificados) > 10:
        return voltar_com_erro(
            "Envie no máximo 10 certificados."
        )

    for arquivo in certificados:
        erro_foto = validar_foto(arquivo)

        if erro_foto:
            return voltar_com_erro(
                f"Certificado inválido: {erro_foto}"
            )

    digitos = "".join(c for c in cpf if c.isdigit())

    cpf_formatado = (
        f"{digitos[:3]}.{digitos[3:6]}."
        f"{digitos[6:9]}-{digitos[9:]}"
    )

    solicitacao = SolicitacaoJornalista.objects.create(
        leitor=leitor,
        nome_completo=nome_completo[:150],
        cpf=cpf_formatado,
        zona=zona,
        bairro=bairro[:100],
        capacidades=habilidades,
    )

    for arquivo in certificados:
        CertificadoSolicitacao.objects.create(
            solicitacao=solicitacao,
            imagem=arquivo,
        )

    return redirect("/leitor/?solicitacao=1#jornalista")


def cpf_valido(cpf):
    digitos = [int(c) for c in cpf if c.isdigit()]

    if len(digitos) != 11 or len(set(digitos)) == 1:
        return False

    for tamanho in (9, 10):
        soma = sum(
            digitos[i] * (tamanho + 1 - i)
            for i in range(tamanho)
        )

        digito = (soma * 10) % 11 % 10

        if digito != digitos[tamanho]:
            return False

    return True


# DECIDIR SOLICITAÇÃO DE JORNALISTA — SOMENTE ADMINISTRADOR
@require_POST
def decidir_solicitacao(request, id, acao):
    if not eh_administrador(request):
        return (
            redirecionar_painel(request)
            if usuario_logado(request)
            else redirect("login")
        )

    solicitacao = get_object_or_404(
        SolicitacaoJornalista,
        id=id,
    )

    if solicitacao.status in ["aceita", "recusada"]:
        return redirect("/administracao/#solicitacoes")

    if acao == "entrevista":
        data = parse_datetime(
            request.POST.get("data_entrevista", "")
        )

        if data:
            if timezone.is_naive(data):
                data = timezone.make_aware(data)

            solicitacao.data_entrevista = data

            solicitacao.detalhes_entrevista = request.POST.get(
                "detalhes_entrevista", ""
            ).strip()[:250]

            solicitacao.status = "entrevista"
            solicitacao.save()

    elif acao in ["liberar", "aceitar"] and solicitacao.status in [
        "pendente",
        "entrevista",
    ]:
        solicitacao.status = "aceita"
        solicitacao.save()

        solicitacao.leitor.jornalista = True
        solicitacao.leitor.save()

    elif acao == "recusar":
        solicitacao.status = "recusada"
        solicitacao.save()

    return redirect("/administracao/#solicitacoes")


















































# ADICIONAR OU REMOVER FAVORITOS
@require_POST
def alternar_favorito(request, id):
    from django.shortcuts import get_object_or_404
    from .modelos_supabase import SupabaseNoticia

    if not eh_leitor(request):
        return redirect("login")

    # Confirma se a notícia existe no Supabase
    get_object_or_404(
        SupabaseNoticia,
        id=id,
        status="publicado",
    )

    favoritos = request.session.get("favoritos", [])

    # Garante que os IDs sejam comparados como números
    favoritos = [int(item) for item in favoritos]

    if id in favoritos:
        favoritos.remove(id)
    else:
        favoritos.append(id)

    request.session["favoritos"] = favoritos

    destino = request.POST.get("next", "")

    if destino and url_has_allowed_host_and_scheme(
        destino,
        allowed_hosts={request.get_host()},
    ):
        return redirect(destino)

    return redirect("/leitor/#salvos")