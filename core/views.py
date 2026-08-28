import os
import json
import io
from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from google import genai
from google.genai import types
import PyPDF2

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

SYSTEM_PROMPT = """Analise o conteudo dos slides fornecido e organize as informacoes em uma estrutura hierarquica para um mapa mental.

Como escrever:
- Direto ao ponto. Sem introducao, sem conclusao.
- Cada explicacao tem no maximo duas frases.
- Quando cabivel, use um exemplo concreto do cotidiano para fixar o conceito.
- Linguagem simples, como quem explica para um colega.
- Sem frases feitas, sem formalismos desnecessarios.

Retorne APENAS um JSON valido neste formato:
{
  "tema": "Nome do tema",
  "topicos": [
    {
      "nome": "Nome do Topico",
      "descricao": "Explicacao objetiva do conceito.",
      "subtopicos": [
        {
          "nome": "Nome do Subtopico",
          "descricao": "Explicacao com exemplo pratico, se couber."
        }
      ]
    }
  ]
}

Gere entre 4 e 7 topicos principais, cada um com 2 a 5 subtopicos."""


def index(request):
    return render(request, "core/index.html")


def extrair_texto_pdf(arquivo):
    reader = PyPDF2.PdfReader(io.BytesIO(arquivo.read()))
    texto = ""
    for i, page in enumerate(reader.pages):
        texto += f"[Slide {i + 1}]\n{page.extract_text() or ''}\n\n"
    return texto.strip()


@csrf_exempt
@require_POST
def gerar_mapa(request):
    api_key = GEMINI_API_KEY or request.POST.get("api_key", "").strip()
    if not api_key:
        return JsonResponse({"erro": "Chave de API nao configurada."}, status=400)

    tema = request.POST.get("tema", "").strip()
    if not tema:
        return JsonResponse({"erro": "Informe o tema principal."}, status=400)

    foco = request.POST.get("foco", "").strip()
    modelo = request.POST.get("modelo", "gemini-3.6-flash")
    conteudo = ""

    arquivo = request.FILES.get("arquivo")
    if arquivo:
        nome = arquivo.name.lower()
        if nome.endswith(".pdf"):
            try:
                conteudo = extrair_texto_pdf(arquivo)
            except Exception as e:
                return JsonResponse({"erro": f"Erro ao ler PDF: {str(e)}"}, status=400)
        elif nome.endswith(".txt"):
            conteudo = arquivo.read().decode("utf-8", errors="ignore")
        else:
            return JsonResponse({"erro": "Formato nao suportado. Use PDF ou TXT."}, status=400)
    else:
        conteudo = request.POST.get("texto", "").strip()
        if not conteudo:
            return JsonResponse({"erro": "Envie um arquivo ou cole o texto dos slides."}, status=400)

    if len(conteudo) > 14000:
        conteudo = conteudo[:14000] + "\n[conteudo truncado]"

    instrucao_foco = f"\n\nFoco da analise: {foco}" if foco else ""
    prompt = f"{SYSTEM_PROMPT}{instrucao_foco}\n\nTema: {tema}\n\nConteudo dos slides:\n{conteudo}"

    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=modelo,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
            ),
        )
        resultado = json.loads(response.text)
        return JsonResponse({"sucesso": True, "dados": resultado})
    except Exception as e:
        return JsonResponse({"erro": str(e)}, status=500)

