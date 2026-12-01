
import re
import unicodedata


MENSAGEM_BLOQUEIO = (
    "Seu comentário foi bloqueado automaticamente porque "
    "pode violar nossas diretrizes de respeito."
)


CATEGORIAS_MODERACAO = {
    "racismo": "Racismo e injúria racial",
    "lgbtfobia": "Homofobia, transfobia e LGBTfobia",
    "machismo": "Machismo, misoginia e assédio",
    "preconceito": "Xenofobia, capacitismo e intolerância religiosa",
    "agressao": "Agressões verbais e ameaças",
    "personalizado": "Termo cadastrado pela administração",
}


# Dicionário inicial. A lista será ampliada e revisada
# antes de integrar a moderação ao sistema.
DICIONARIO_PADRAO = [
    {"termo": "idiota", "categoria": "agressao"},
    {"termo": "imbecil", "categoria": "agressao"},
    {"termo": "babaca", "categoria": "agressao"},
]


def substituir_leetspeak(texto):
    substituicoes = str.maketrans({
        "@": "a",
        "4": "a",
        "3": "e",
        "1": "i",
        "|": "i",
        "0": "o",
        "$": "s",
        "5": "s",
        "7": "t",
        "+": "t",
    })

    return texto.translate(substituicoes)


def normalizar_texto(texto):
    sem_acentos = unicodedata.normalize(
        "NFD", str(texto or "")
    )

    sem_acentos = "".join(
        caractere
        for caractere in sem_acentos
        if unicodedata.category(caractere) != "Mn"
    ).lower()

    leet = substituir_leetspeak(sem_acentos)

    sem_separadores = re.sub(
        r"(?<=[a-z0-9])[.\-_*~`'\"/|\\,;:!?]+(?=[a-z0-9])",
        "",
        leet,
    )

    base_limpa = re.sub(
        r"[^a-z0-9]+", " ", sem_separadores
    )

    base_limpa = re.sub(
        r"\s+", " ", base_limpa
    ).strip()

    letras_juntadas = re.sub(
        r"\b(?:[a-z]\s+){2,}[a-z]\b",
        lambda resultado: re.sub(
            r"\s+", "", resultado.group()
        ),
        base_limpa,
    )

    sem_alongamentos = re.sub(
        r"([a-z])\1+", r"\1", letras_juntadas
    )

    compacto = re.sub(
        r"\s+", "", letras_juntadas
    )

    return {
        "base_limpa": base_limpa,
        "letras_juntadas": letras_juntadas,
        "sem_alongamentos": sem_alongamentos,
        "compacto": compacto,
    }


def construir_variantes_termo(termo):
    normalizado = normalizar_texto(termo)

    palavras = normalizado["letras_juntadas"].split()

    return {
        "termo_original": termo,
        "frase_normalizada": normalizado["letras_juntadas"],
        "frase_dedup": normalizado["sem_alongamentos"],
        "compact_term": "".join(palavras),
    }


def corresponde_termo(formas_texto, variante):
    frase = variante["frase_normalizada"]

    if not frase:
        return False

    sufixo_plural = (
        "s?" if len(frase) >= 4 and " " not in frase else ""
    )

    padrao = rf"(^|\s){re.escape(frase)}{sufixo_plural}(\s|$)"

    if (
        re.search(padrao, formas_texto["base_limpa"], re.I)
        or re.search(padrao, formas_texto["letras_juntadas"], re.I)
    ):
        return True

    frase_dedup = variante["frase_dedup"]

    if frase_dedup and len(frase_dedup) >= 3:
        sufixo = (
            "s?"
            if len(frase_dedup) >= 4 and " " not in frase_dedup
            else ""
        )

        padrao_dedup = (
            rf"(^|\s){re.escape(frase_dedup)}{sufixo}(\s|$)"
        )

        if re.search(
            padrao_dedup,
            formas_texto["sem_alongamentos"],
            re.I,
        ):
            return True

    compact_term = variante["compact_term"]

    if (
        len(compact_term) >= 7
        and " " in frase
        and compact_term in formas_texto["compacto"]
    ):
        return True

    return False


def analisar_comentario(texto, termos_personalizados=None):
    original = str(texto or "").strip()

    if not original:
        return {
            "bloqueado": False,
            "termo": "",
            "categoria": "",
            "mensagem": "",
        }

    formas_texto = normalizar_texto(original)

    termos_personalizados = termos_personalizados or []

    todos_termos = termos_personalizados + DICIONARIO_PADRAO

    for item in todos_termos:
        variante = construir_variantes_termo(item["termo"])

        if corresponde_termo(formas_texto, variante):
            categoria = item.get("categoria", "personalizado")

            return {
                "bloqueado": True,
                "termo": item["termo"],
                "categoria": categoria,
                "categoria_label": CATEGORIAS_MODERACAO.get(
                    categoria,
                    CATEGORIAS_MODERACAO["personalizado"],
                ),
                "mensagem": MENSAGEM_BLOQUEIO,
            }

    return {
        "bloqueado": False,
        "termo": "",
        "categoria": "",
        "mensagem": "",
    }
