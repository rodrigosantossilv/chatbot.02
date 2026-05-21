"""
============================================================
 ChatBot FashionFlow - E-commerce de Moda
 Baseado na Matriz de Conhecimento (fluxo_chatbot_loja.csv)
 Grupo: VENDAS | Projeto: ChatBot FashionFlow
============================================================
"""

# ─────────────────────────────────────────────────────────────
# BLOCO 1 — IMPORTAÇÕES DE BIBLIOTECAS
# Aqui chamamos ferramentas prontas do Python que vamos usar.
# ─────────────────────────────────────────────────────────────

import csv          # Biblioteca para ler arquivos .csv (nossa planilha)
import random       # Biblioteca para gerar números aleatórios (código de rastreio)
import unicodedata  # Biblioteca para tratar acentos (ã, é, ç etc.)


# ─────────────────────────────────────────────────────────────
# BLOCO 2 — CONFIGURAÇÃO DO ATENDENTE FÍSICO
# Define o telefone e a mensagem que aparecem quando o bot
# não consegue entender o cliente por 2 vezes seguidas.
# ─────────────────────────────────────────────────────────────

ATENDENTE_TELEFONE = "(75) 99999-9999"  # Número do atendente humano

# Mensagem completa de redirecionamento ao atendente
ATENDENTE_MSG = (
    f"\n⚠️  Não consegui entender sua solicitação.\n"
    f"📞 Para falar com um atendente humano, ligue: {ATENDENTE_TELEFONE}\n"
    f"   Ou aguarde — um atendente entrará em contato em breve.\n"
)


# ─────────────────────────────────────────────────────────────
# BLOCO 3 — FUNÇÕES UTILITÁRIAS
# Pequenas funções auxiliares usadas por todo o programa.
# ─────────────────────────────────────────────────────────────

def normalizar(texto: str) -> str:
    """
    Recebe um texto e devolve ele sem acentos e em letras minúsculas.
    Exemplo: "Olá" → "ola" | "Camiseta" → "camiseta"
    Isso garante que "Oi", "OI" e "oi" sejam tratados igual.
    """
    # Passo 1: Separa as letras dos seus acentos (ex: "ã" vira "a" + til)
    texto = unicodedata.normalize("NFD", texto)
    # Passo 2: Remove os acentos (caracteres da categoria "Mn" = Mark, Nonspacing)
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    # Passo 3: Converte tudo para minúsculo e remove espaços das bordas
    return texto.lower().strip()


def contem_palavra(entrada: str, palavras: list[str]) -> bool:
    """
    Verifica se alguma das palavras da lista está contida no texto digitado.
    Retorna True se encontrou, False se não encontrou.

    Exemplo:
        entrada  = "quero uma camiseta azul"
        palavras = ["camiseta", "camisa"]
        → Retorna True, porque "camiseta" está dentro da entrada
    """
    entrada_norm = normalizar(entrada)          # normaliza o que o usuário digitou
    for p in palavras:                          # percorre cada palavra da lista
        p_norm = normalizar(p.strip())          # normaliza a palavra da lista também
        if p_norm and p_norm in entrada_norm:   # verifica se ela está na entrada
            return True                         # achou! para a busca e retorna True
    return False                                # não achou nenhuma → retorna False


# ─────────────────────────────────────────────────────────────
# BLOCO 4 — CARREGAMENTO DA PLANILHA (CSV)
# Lê o arquivo fluxo_chatbot_loja.csv e transforma cada linha
# em um dicionário com: intenção, palavras-chave e resposta.
# ─────────────────────────────────────────────────────────────

def carregar_planilha(caminho: str) -> list[dict]:
    """
    Abre o arquivo CSV e retorna uma lista de dicionários.
    Cada dicionário representa uma linha da planilha:
      {
        "intencao": "Saudação",
        "palavras": ["oi", "olá", "bom dia"],
        "resposta": "Olá! Bem-vindo..."
      }
    """
    intencoes = []  # lista que vai guardar todas as intenções lidas

    # Abre o arquivo CSV com codificação utf-8-sig (suporta caracteres especiais do Excel)
    with open(caminho, newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f)          # cria o leitor de CSV

        for linha in reader:            # percorre linha por linha da planilha
            if len(linha) < 3:          # ignora linhas incompletas (menos de 3 colunas)
                continue

            # Pega cada coluna da linha:
            intencao   = linha[0].strip()   # Coluna A: nome da intenção
            palavras_raw = linha[1]         # Coluna B: palavras-chave (separadas por vírgula)
            resposta   = linha[2]           # Coluna C: resposta do bot

            # Limpa as aspas extras que o Excel coloca nas células
            # Exemplo: '"oi", "olá"' → ["oi", "olá"]
            palavras = [
                p.strip().strip('"').strip("'")
                for p in palavras_raw.split(",")
                if p.strip().strip('"').strip("'")
            ]

            # Adiciona o dicionário dessa linha na lista
            intencoes.append({
                "intencao": intencao,
                "palavras": palavras,
                "resposta": resposta,
            })

    return intencoes  # devolve a lista completa de intenções


# ─────────────────────────────────────────────────────────────
# BLOCO 5 — MOTOR DE INTENÇÃO
# Função que busca na planilha qual intenção combina com
# o que o usuário digitou, e retorna a resposta correspondente.
# ─────────────────────────────────────────────────────────────

def buscar_resposta(entrada: str, intencoes: list[dict]) -> tuple[str | None, str | None]:
    """
    Percorre todas as intenções da planilha e verifica se alguma
    palavra-chave está presente no que o usuário digitou.
    Retorna (nome_da_intencao, resposta) ou (None, None) se não encontrou.
    """
    for item in intencoes:                              # testa cada intenção da planilha
        if contem_palavra(entrada, item["palavras"]):   # alguma palavra bate?
            return item["intencao"], item["resposta"]   # sim → retorna intenção e resposta
    return None, None                                   # nenhuma bateu → retorna None


# ─────────────────────────────────────────────────────────────
# BLOCO 6 — LISTA DE ESTADOS DO FLUXO
# O bot funciona como uma conversa em etapas (estados).
# Cada estado representa em que ponto da compra o cliente está.
# ─────────────────────────────────────────────────────────────

ESTADOS = [
    "aguardando_saudacao",   # 1. Esperando o cliente dizer "oi"
    "escolhendo_produto",    # 2. Perguntando qual produto o cliente quer
    "escolhendo_tamanho",    # 3. Perguntando o tamanho do produto
    "confirmando_carrinho",  # 4. Perguntando se adiciona ao carrinho
    "confirmando_compra",    # 5. Perguntando se quer finalizar a compra
    "escolhendo_pagamento",  # 6. Perguntando a forma de pagamento
    "informando_parcelas",   # 7. Só para crédito: pergunta quantas parcelas
    "informando_endereco",   # 8. Pedindo o endereço de entrega
    "acompanhando_entrega",  # 9. Perguntando se quer rastrear o pedido
    "encerrado",             # 10. Conversa encerrada
]


# ─────────────────────────────────────────────────────────────
# BLOCO 7 — DICIONÁRIOS DE PALAVRAS-CHAVE
# Grupos de palavras que representam cada tipo de resposta.
# Incluem erros de digitação comuns para aceitar variações.
# ─────────────────────────────────────────────────────────────

# Palavras que significam "SIM" (incluindo erros comuns)
KW_SIM = ["sim", "quero", "adicionar", "adiconar", "adcionar", "adcioar",
          "finalizar", "pagar", "finalisar", "acompanhar", "aconpanhar",
          "continuar", "s"]

# Palavras que significam "NÃO" (incluindo variações de acento)
KW_NAO = ["nao", "não", "nâo", "naõ", "nao quero", "não quero",
          "nao obrigado", "não obrigado", "n"]

# Dicionário: cada produto tem uma lista de variações de escrita
KW_PRODUTOS = {
    "Camiseta": ["camisa", "camisas", "camiseta", "camisetas",
                 "camizeta", "camizetas", "camiza", "camizas", "camica", "camicas"],
    "Calça":    ["calca", "calcas", "calça", "calças", "cauça", "calsa", "calsas"],
    "Vestido":  ["vestido", "vestidos", "veistido", "veistidos", "vetido", "vetidos"],
}

# Tamanhos válidos (todos em minúsculo para comparar após normalizar)
KW_TAMANHOS = ["pp", "p", "m", "g", "gg"]

# Formas de pagamento com variações de escrita
KW_PAGAMENTO = {
    "PIX":     ["pix", "pics", "piks", "px"],
    "Crédito": ["credito", "creditu", "cartao credito", "cartão crédito",
                "credto", "cartao de credito"],
    "Débito":  ["debito", "debitu", "cartao debito", "cartão débito",
                "debto", "cartao de debito"],
    "Boleto":  ["boleto", "boletos", "boletu", "bolet", "boleto bancario"],
}

# Palavras de agradecimento que encerram o atendimento
KW_AGRADECIMENTO = ["obrigado", "obrigada", "valeu", "obrigadu", "obrigdo",
                    "brigado", "brigada", "vlw", "obg", "grato", "grata"]

# Saudações que iniciam o atendimento
KW_SAUDACAO = ["oi", "ola", "olá", "bom dia", "boa tarde", "boa noite",
               "tudo bem", "tudo bom"]

# Tabela de preços de cada produto
PRECOS = {"Camiseta": 99.90, "Calça": 149.90, "Vestido": 199.90}


# ─────────────────────────────────────────────────────────────
# BLOCO 8 — CLASSE PRINCIPAL DO CHATBOT
# Uma classe é como uma "planta" que define o comportamento
# do bot. Ela guarda o estado atual e processa cada mensagem.
# ─────────────────────────────────────────────────────────────

class ChatBotFashionFlow:

    # ── Método __init__: executado ao criar o bot ─────────────
    def __init__(self, caminho_csv: str):
        """
        Inicializa o bot carregando a planilha e definindo
        as variáveis que guardam o progresso da conversa.
        """
        self.intencoes = carregar_planilha(caminho_csv)  # carrega a planilha CSV

        # Estado inicial: bot começa esperando uma saudação
        self.estado = "aguardando_saudacao"

        # Variáveis que guardam as escolhas do cliente durante a conversa
        self.produto_selecionado  = None   # ex: "Camiseta"
        self.tamanho_selecionado  = None   # ex: "M"
        self.pagamento_selecionado = None  # ex: "PIX"
        self.parcelas             = None   # ex: 3 (só para crédito)
        self.carrinho             = []     # lista de produtos adicionados
        self.tentativas_erro      = 0      # conta quantas vezes o bot não entendeu


    # ─────────────────────────────────────────────────────────
    # BLOCO 9 — MÉTODOS AUXILIARES (HELPERS)
    # Funções pequenas que facilitam verificações repetidas
    # dentro da lógica principal.
    # ─────────────────────────────────────────────────────────

    def _sim(self, texto: str) -> bool:
        """Verifica se o texto digitado significa 'sim'."""
        return contem_palavra(texto, KW_SIM)

    def _nao(self, texto: str) -> bool:
        """Verifica se o texto digitado significa 'não'."""
        return contem_palavra(texto, KW_NAO)

    def _produto(self, texto: str) -> str | None:
        """
        Verifica se o texto menciona algum produto do catálogo.
        Retorna o nome do produto (ex: "Camiseta") ou None.
        """
        for nome, kws in KW_PRODUTOS.items():       # percorre cada produto
            if contem_palavra(texto, kws):          # alguma variação bateu?
                return nome                         # retorna o nome do produto
        return None                                 # nenhum produto identificado

    def _tamanho(self, texto: str) -> str | None:
        """
        Verifica se o texto é um tamanho válido (PP, P, M, G, GG).
        Retorna o tamanho em maiúsculo ou None se inválido.
        """
        tn = normalizar(texto)          # normaliza o texto (ex: "GG" → "gg")
        for t in KW_TAMANHOS:           # percorre os tamanhos válidos
            if t == tn:                 # é exatamente este tamanho?
                return t.upper()        # retorna em maiúsculo (ex: "gg" → "GG")
        return None                     # tamanho não reconhecido

    def _pagamento(self, texto: str) -> str | None:
        """
        Verifica se o texto menciona uma forma de pagamento.
        Retorna o nome da forma (ex: "PIX") ou None.
        """
        for nome, kws in KW_PAGAMENTO.items():  # percorre cada forma de pagamento
            if contem_palavra(texto, kws):       # alguma variação bateu?
                return nome                      # retorna o nome (ex: "Crédito")
        return None                              # pagamento não reconhecido

    def _resposta_planilha(self, intencao_alvo: str) -> str:
        """
        Busca a resposta de uma intenção específica diretamente
        na planilha pelo nome da intenção.
        """
        for item in self.intencoes:
            if item["intencao"].lower() == intencao_alvo.lower():
                return item["resposta"]
        return ""  # retorna vazio se não encontrar

    def _atendente(self) -> str:
        """
        Incrementa o contador de erros consecutivos.
        - Na 1ª vez: pede para repetir e mostra o telefone.
        - Na 2ª vez ou mais: exibe a mensagem completa de redirecionamento.
        """
        self.tentativas_erro += 1               # aumenta o contador de erros
        if self.tentativas_erro >= 2:           # errou 2 vezes seguidas?
            return ATENDENTE_MSG                # redireciona ao atendente humano
        # Primeira vez: mensagem mais suave
        return (
            "Não consegui entender. Pode repetir de outra forma?\n"
            f"(Se preferir falar com um atendente: {ATENDENTE_TELEFONE})"
        )


    # ─────────────────────────────────────────────────────────
    # BLOCO 10 — MÉTODO PROCESSAR (CORAÇÃO DO BOT)
    # Recebe o que o usuário digitou e decide o que responder
    # baseado no estado atual da conversa (máquina de estados).
    # ─────────────────────────────────────────────────────────

    def processar(self, entrada: str) -> tuple[str, bool]:
        """
        Processa a mensagem do usuário e retorna uma tupla:
          (resposta_do_bot, conversa_encerrada)

        A lógica funciona como uma MÁQUINA DE ESTADOS:
        dependendo do estado atual, o bot espera um tipo
        diferente de resposta e reage de forma diferente.
        """
        texto = entrada.strip()         # remove espaços desnecessários
        norm  = normalizar(texto)       # versão normalizada (sem acentos, minúsculo)

        # ── Verificações globais (valem em qualquer estado) ──

        # Se o usuário digitar "sair", encerra imediatamente
        if norm == "sair":
            self.estado = "encerrado"
            return "Atendimento encerrado. Obrigado pela preferência!", True

        # Se o usuário agradecer, também encerra o atendimento
        if contem_palavra(texto, KW_AGRADECIMENTO):
            self.estado = "encerrado"
            return (
                "Nós que agradecemos pela preferência! "
                "Esperamos você novamente em nossa loja. Atendimento encerrado.", True
            )

        # Variáveis locais para montar a resposta
        resposta  = ""      # texto que o bot vai responder
        encerrado = False   # flag: True = encerra o loop depois desta resposta

        # ════════════════════════════════════════════════════
        # MÁQUINA DE ESTADOS — cada bloco abaixo corresponde
        # a uma etapa da conversa. O bot só executa o bloco
        # do estado em que está no momento.
        # ════════════════════════════════════════════════════

        # ── ESTADO 1: Aguardando saudação ───────────────────
        # Bot espera o cliente dizer "oi", "bom dia" etc.
        if self.estado == "aguardando_saudacao":
            if contem_palavra(texto, KW_SAUDACAO):      # reconheceu saudação?
                self.tentativas_erro = 0                # reseta o contador de erros
                self.estado = "escolhendo_produto"      # avança para o próximo estado
                resposta = (
                    "Olá! Seja bem-vindo(a) à FashionFlow! 👗\n"
                    "Temos: Camisetas, Calças e Vestidos.\n"
                    "Qual produto você gostaria de ver?"
                )
            else:
                resposta = (
                    self._atendente() or
                    "Olá! Para iniciar o atendimento, envie uma saudação. Ex: 'oi' ou 'bom dia'."
                )

        # ── ESTADO 2: Escolhendo produto ────────────────────
        # Bot espera o cliente informar qual produto quer.
        # Se disser "não" ou "sair", encerra o atendimento gentilmente.
        elif self.estado == "escolhendo_produto":
            produto = self._produto(texto)              # tenta identificar o produto
            if produto:                                 # identificou?
                self.tentativas_erro = 0
                self.produto_selecionado = produto      # salva o produto escolhido
                preco = PRECOS[produto]                 # busca o preço na tabela
                self.estado = "escolhendo_tamanho"      # avança de estado
                resposta = (
                    f"Ótima escolha! 😊 {produto} por R$ {preco:.2f}.\n"
                    f"Tamanhos disponíveis: PP, P, M, G e GG.\n"
                    f"Qual tamanho você deseja?"
                )
            elif self._nao(texto):
                # Cliente não quer comprar nada → encerra com educação
                self.tentativas_erro = 0
                self.estado = "encerrado"
                resposta = (
                    "Tudo bem! Se precisar de ajuda futuramente, estaremos aqui. 😊\n"
                    "Obrigado por visitar a FashionFlow! Até logo!"
                )
                encerrado = True
            else:
                # Não reconheceu nenhum produto → orienta novamente
                self.tentativas_erro += 1
                if self.tentativas_erro >= 2:
                    resposta = (
                        f"Não reconheci o produto. 😕\n"
                        f"Nosso catálogo tem: Camisetas, Calças e Vestidos.\n"
                        f"Digite o nome de um deles ou fale com um atendente: {ATENDENTE_TELEFONE}"
                    )
                else:
                    resposta = (
                        "Não entendi qual produto você quer. 🤔\n"
                        "Temos disponível: Camiseta, Calça ou Vestido.\n"
                        "Qual desses você gostaria de ver?"
                    )

        # ── ESTADO 3: Escolhendo tamanho ────────────────────
        # Bot espera o cliente informar o tamanho (PP, P, M, G, GG).
        # Se disser "não" ou "voltar", retorna à escolha de produto.
        elif self.estado == "escolhendo_tamanho":
            tamanho = self._tamanho(texto)              # tenta identificar o tamanho
            if tamanho:
                self.tentativas_erro = 0
                self.tamanho_selecionado = tamanho      # salva o tamanho escolhido
                self.estado = "confirmando_carrinho"    # avança de estado
                resposta = (
                    f"Tamanho {tamanho} selecionado. ✅\n"
                    f"Deseja adicionar {self.produto_selecionado} ao carrinho? (sim/não)"
                )
            elif self._nao(texto) or normalizar(texto) in ["voltar", "outro", "mudar"]:
                # Cliente quer mudar de produto → volta ao estado anterior
                self.tentativas_erro = 0
                self.estado = "escolhendo_produto"
                self.produto_selecionado = None
                resposta = (
                    "Sem problemas! Vamos escolher outro produto. 👗\n"
                    "Temos: Camiseta, Calça ou Vestido. Qual você prefere?"
                )
            else:
                self.tentativas_erro += 1
                if self.tentativas_erro >= 2:
                    resposta = (
                        f"Tamanho não reconhecido. 😕\n"
                        f"Os tamanhos disponíveis são: PP, P, M, G ou GG.\n"
                        f"Digite somente o tamanho, por exemplo: M"
                    )
                else:
                    resposta = (
                        "Não reconheci esse tamanho. 🤔\n"
                        "Por favor, escolha entre: PP, P, M, G ou GG."
                    )

        # ── ESTADO 4: Confirmando adição ao carrinho ────────
        # Bot pergunta se o cliente quer adicionar o item ao carrinho.
        elif self.estado == "confirmando_carrinho":
            if self._sim(texto):                        # cliente disse sim?
                self.tentativas_erro = 0
                item = {
                    "produto": self.produto_selecionado,
                    "tamanho": self.tamanho_selecionado,
                    "preco":   PRECOS[self.produto_selecionado],
                }
                self.carrinho.append(item)              # adiciona o item ao carrinho
                self.estado = "confirmando_compra"
                resposta = (
                    f"✅ {self.produto_selecionado} tamanho {self.tamanho_selecionado} "
                    f"adicionado ao carrinho!\n"
                    f"Gostaria de finalizar a compra ou adicionar mais produtos? (finalizar/continuar)"
                )
            elif self._nao(texto):                      # cliente disse não?
                self.tentativas_erro = 0
                self.estado = "escolhendo_produto"      # volta a oferecer produtos
                self.produto_selecionado = None
                self.tamanho_selecionado = None
                resposta = (
                    "Sem problemas! Vamos escolher outro. 😊\n"
                    "Temos: Camiseta, Calça ou Vestido. Qual você prefere?"
                )
            else:
                resposta = (
                    self._atendente() or
                    "Responda com SIM para adicionar ao carrinho ou NÃO para escolher outro produto."
                )

        # ── ESTADO 5: Confirmando finalização da compra ─────
        # Bot pergunta se o cliente quer fechar o pedido ou continuar comprando.
        elif self.estado == "confirmando_compra":
            continuar = contem_palavra(texto, ["continuar", "mais", "outro", "outra", "adicionar"])
            if continuar:
                self.tentativas_erro = 0
                self.estado = "escolhendo_produto"
                self.produto_selecionado = None
                self.tamanho_selecionado = None
                itens = len(self.carrinho)
                resposta = (
                    f"Ótimo! Você já tem {itens} item(ns) no carrinho. 🛒\n"
                    f"Temos: Camiseta, Calça ou Vestido. Qual você quer adicionar?"
                )
            elif self._sim(texto) or contem_palavra(texto, ["finalizar", "pagar", "fechar"]):
                self.tentativas_erro = 0
                self.estado = "escolhendo_pagamento"
                total = sum(i["preco"] for i in self.carrinho)
                itens_txt = "\n".join(
                    f"  • {i['produto']} tamanho {i['tamanho']} — R$ {i['preco']:.2f}"
                    for i in self.carrinho
                )
                resposta = (
                    f"🛒 Resumo do carrinho:\n{itens_txt}\n"
                    f"Total: R$ {total:.2f}\n\n"
                    f"Qual será a forma de pagamento?\n"
                    f"PIX | Crédito | Débito | Boleto"
                )
            elif self._nao(texto):
                self.tentativas_erro = 0
                self.estado = "encerrado"
                resposta = (
                    "Tudo bem! Seu carrinho foi cancelado. 😊\n"
                    "Obrigado por visitar a FashionFlow! Volte sempre."
                )
                encerrado = True
            else:
                resposta = (
                    self._atendente() or
                    "Digite 'finalizar' para pagar, 'continuar' para adicionar mais produtos\n"
                    "ou 'não' para cancelar."
                )

        # ── ESTADO 6: Escolhendo forma de pagamento ─────────
        # Bot espera o cliente informar como vai pagar.
        elif self.estado == "escolhendo_pagamento":
            pagamento = self._pagamento(texto)          # identifica a forma de pagamento
            if pagamento:
                self.tentativas_erro = 0
                self.pagamento_selecionado = pagamento
                if pagamento == "Crédito":
                    self.estado = "informando_parcelas"
                    resposta = "Cartão de crédito selecionado. 💳\nEm quantas vezes deseja parcelar? (ex: 1, 2, 3...)"
                else:
                    self.estado = "informando_endereco"
                    resposta = f"Pagamento via {pagamento} selecionado. ✅\nAgora informe o endereço completo para entrega:"
            else:
                self.tentativas_erro += 1
                if self.tentativas_erro >= 2:
                    resposta = (
                        f"Não reconheci a forma de pagamento. 😕\n"
                        f"Escolha uma das opções: PIX, Crédito, Débito ou Boleto.\n"
                        f"Ou fale com um atendente: {ATENDENTE_TELEFONE}"
                    )
                else:
                    resposta = (
                        "Não entendi a forma de pagamento. 🤔\n"
                        "As opções disponíveis são: PIX, Crédito, Débito ou Boleto."
                    )

        # ── ESTADO 7: Informando parcelas (só para crédito) ─
        # Bot espera o cliente digitar um número de parcelas.
        elif self.estado == "informando_parcelas":
            if norm.isdigit():                          # o texto é só número?
                self.tentativas_erro = 0
                self.parcelas = int(norm)               # converte para inteiro e salva
                self.estado = "informando_endereco"
                total = sum(i["preco"] for i in self.carrinho)
                valor_parc = total / self.parcelas
                resposta = (
                    f"Parcelado em {self.parcelas}x de R$ {valor_parc:.2f}. ✅\n"
                    f"Agora informe o endereço completo para entrega:"
                )
            else:
                resposta = (
                    self._atendente() or
                    "Por favor, digite apenas o número de parcelas. Exemplo: 3"
                )

        # ── ESTADO 8: Informando endereço ───────────────────
        # Bot espera o cliente digitar o endereço de entrega.
        elif self.estado == "informando_endereco":
            if len(texto) >= 10:                        # endereço com pelo menos 10 caracteres
                self.tentativas_erro = 0
                self.estado = "acompanhando_entrega"
                resposta = (
                    f"📦 Endereço confirmado: {texto}\n"
                    f"Prazo estimado: 4 a 10 dias úteis.\n"
                    f"Deseja receber o código de rastreio? (sim/não)"
                )
            else:
                resposta = (
                    self._atendente() or
                    "Endereço muito curto. Digite o endereço completo. Ex: Rua das Flores, 123, Feira de Santana BA"
                )

        # ── ESTADO 9: Acompanhando entrega ──────────────────
        # Bot pergunta se o cliente quer o código de rastreio.
        elif self.estado == "acompanhando_entrega":
            if self._sim(texto):
                self.tentativas_erro = 0
                self.estado = "encerrado"
                # Gera um código de rastreio aleatório no formato BR + 9 dígitos
                codigo = f"BR{random.randint(100000000, 999999999)}"
                resposta = (
                    f"🚚 Seu pedido está em preparação!\n"
                    f"Código de rastreio: {codigo}\n"
                    f"Você receberá atualizações da entrega.\n\n"
                    f"Obrigado por comprar na FashionFlow! Volte sempre. 😊"
                )
                encerrado = True    # sinaliza que a conversa acabou
            elif self._nao(texto):
                self.tentativas_erro = 0
                self.estado = "encerrado"
                resposta = (
                    "Pedido finalizado com sucesso! ✅\n"
                    "Obrigado por comprar na FashionFlow! Volte sempre. 😊"
                )
                encerrado = True    # sinaliza que a conversa acabou
            else:
                resposta = self._atendente() or "Responda com SIM ou NÃO."

        # ── Estado desconhecido / encerrado ─────────────────
        else:
            resposta  = "Atendimento encerrado. Obrigado!"
            encerrado = True

        # Retorna a resposta e se a conversa terminou
        return resposta, encerrado


# ─────────────────────────────────────────────────────────────
# BLOCO 11 — BANNER DE APRESENTAÇÃO
# Texto decorativo exibido no início do programa no terminal.
# ─────────────────────────────────────────────────────────────

BANNER = """
╔══════════════════════════════════════════╗
║        FashionFlow - ChatBot 🛍️          ║
║   E-commerce de Moda | Grupo: VENDAS     ║
╠══════════════════════════════════════════╣
║  Digite 'sair' a qualquer momento para   ║
║  encerrar o atendimento.                 ║
╚══════════════════════════════════════════╝
"""


# ─────────────────────────────────────────────────────────────
# BLOCO 12 — FUNÇÃO MAIN (PONTO DE ENTRADA DO PROGRAMA)
# É aqui que o programa começa a rodar de verdade.
# Ela exibe o banner, cria o bot e inicia o loop de conversa.
# ─────────────────────────────────────────────────────────────

def main():
    print(BANNER)                               # exibe o banner no terminal

    caminho_csv = "fluxo_chatbot_loja__2_.csv"  # nome do arquivo da planilha

    # Tenta criar o bot; se o CSV não existir, avisa o usuário
    try:
        bot = ChatBotFashionFlow(caminho_csv)
    except FileNotFoundError:
        print(f"❌ Arquivo '{caminho_csv}' não encontrado.")
        print("   Coloque o CSV na mesma pasta do script e tente novamente.")
        return  # encerra a função sem iniciar o loop

    # Mensagem inicial antes do loop começar
    print("Bot: Olá! Para iniciar, envie uma saudação (ex: oi, bom dia).\n")

    # ── Loop principal da conversa ────────────────────────
    # Fica rodando indefinidamente até o atendimento ser encerrado.
    while True:
        try:
            entrada = input("Você: ").strip()   # lê o que o usuário digitou
        except (EOFError, KeyboardInterrupt):   # usuário fechou o terminal (Ctrl+C)
            print("\nBot: Atendimento encerrado. Até logo!")
            break                               # sai do loop

        if not entrada:                         # usuário pressionou Enter sem digitar nada
            continue                            # ignora e pede de novo

        # Envia a entrada para o bot processar e recebe a resposta
        resposta, encerrado = bot.processar(entrada)

        print(f"\nBot: {resposta}\n")           # exibe a resposta do bot

        if encerrado:                           # a conversa terminou?
            break                               # sai do loop e encerra o programa


# ─────────────────────────────────────────────────────────────
# BLOCO 13 — PONTO DE INÍCIO
# Esta linha garante que main() só roda quando você executar
# este arquivo diretamente (python chatbot.py).
# Se outro arquivo importar este, main() NÃO será chamado.
# ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    main()
