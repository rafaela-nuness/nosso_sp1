
from django.db import models


class SupabaseCategoria(models.Model):
    id = models.BigAutoField(primary_key=True)
    nome = models.TextField(unique=True)
    descricao = models.TextField()

    class Meta:
        managed = False
        db_table = "categorias"


class SupabaseUsuario(models.Model):
    id = models.UUIDField(primary_key=True)
    nome = models.TextField()
    email = models.TextField(unique=True)
    foto_perfil = models.TextField()
    tipo_usuario = models.TextField()
    data_cadastro = models.DateTimeField()

    class Meta:
        managed = False
        db_table = "usuarios"


class SupabaseNoticia(models.Model):
    id = models.BigAutoField(primary_key=True)
    titulo = models.TextField()
    resumo = models.TextField()
    conteudo = models.TextField()
    imagem = models.TextField()
    categoria = models.ForeignKey(
        SupabaseCategoria,
        on_delete=models.DO_NOTHING,
        db_column="categoria_id",
    )
    autor = models.ForeignKey(
        SupabaseUsuario,
        on_delete=models.DO_NOTHING,
        db_column="autor_id",
    )
    bairro = models.TextField()
    rua = models.TextField()
    local = models.TextField()
    regiao = models.TextField()
    tags = models.TextField()
    status = models.TextField()
    data_publicacao = models.DateTimeField()
    data_atualizacao = models.DateTimeField()

    class Meta:
        managed = False
        db_table = "noticias"


class SupabaseComentario(models.Model):
    id = models.BigAutoField(primary_key=True)
    noticia = models.ForeignKey(
        SupabaseNoticia,
        on_delete=models.DO_NOTHING,
        db_column="noticia_id",
    )
    usuario = models.ForeignKey(
        SupabaseUsuario,
        on_delete=models.DO_NOTHING,
        db_column="usuario_id",
    )
    conteudo = models.TextField()
    status = models.TextField()
    data_criacao = models.DateTimeField()

    class Meta:
        managed = False
        db_table = "comentarios"


class SupabaseDenuncia(models.Model):
    id = models.BigAutoField(primary_key=True)
    comentario = models.ForeignKey(
        SupabaseComentario,
        on_delete=models.DO_NOTHING,
        db_column="comentario_id",
    )
    usuario_denunciante = models.ForeignKey(
        SupabaseUsuario,
        on_delete=models.DO_NOTHING,
        db_column="usuario_denunciante_id",
    )
    motivo = models.TextField()
    status = models.TextField()
    data_denuncia = models.DateTimeField()

    class Meta:
        managed = False
        db_table = "denuncias"
        unique_together = (
            ("comentario", "usuario_denunciante"),
        )


class SupabaseFavorito(models.Model):
    id = models.BigAutoField(primary_key=True)
    usuario = models.ForeignKey(
        SupabaseUsuario,
        on_delete=models.DO_NOTHING,
        db_column="usuario_id",
    )
    noticia = models.ForeignKey(
        SupabaseNoticia,
        on_delete=models.DO_NOTHING,
        db_column="noticia_id",
    )
    data_criacao = models.DateTimeField()

    class Meta:
        managed = False
        db_table = "favoritos"
        unique_together = (
            ("usuario", "noticia"),
        )


class SupabaseSolicitacaoJornalista(models.Model):
    id = models.BigAutoField(primary_key=True)
    leitor = models.ForeignKey(
        SupabaseUsuario,
        on_delete=models.DO_NOTHING,
        db_column="leitor_id",
    )
    nome_completo = models.TextField()
    cpf = models.TextField()
    zona = models.TextField()
    bairro = models.TextField()
    capacidades = models.TextField()
    experiencia = models.TextField()
    curriculo = models.TextField()
    status = models.TextField()
    data_entrevista = models.DateTimeField(
        blank=True,
        null=True,
    )
    detalhes_entrevista = models.TextField()
    data_criacao = models.DateTimeField()

    class Meta:
        managed = False
        db_table = "solicitacoes_jornalista"


class SupabaseCertificadoSolicitacao(models.Model):
    id = models.BigAutoField(primary_key=True)
    solicitacao = models.ForeignKey(
        SupabaseSolicitacaoJornalista,
        on_delete=models.DO_NOTHING,
        db_column="solicitacao_id",
    )
    imagem = models.TextField()

    class Meta:
        managed = False
        db_table = "certificados_solicitacao"
