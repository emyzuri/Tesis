import json

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from langchain_openai import ChatOpenAI

from catalogos.models import Item


@login_required
def preguntar_ia(request):
    try:
        data = json.loads(request.body)
        mensaje_usuario = data.get('mensaje', '')

        # PASO 1: RECUPERACIÓN (Retrieval)
        items = Item.objects.select_related('proveedor', 'categoria').all()
        base_de_conocimiento = ""
        for item in items:
            categoria = item.categoria.nombre if item.categoria else "Sin categoría"
            proveedor = item.proveedor.nombre if item.proveedor else "Sin proveedor"
            base_de_conocimiento += (
                f"- Producto: {item.nombre} | "
                f"Categoría: {categoria} | "
                f"Costo: ${item.costo} | "
                f"Proveedor: {proveedor}\n"
            )

        # PASO 2: AUMENTO (Augmentation)
        prompt = (
            "Eres un asistente virtual de preventa para la empresa Frecanval Cía. Ltda. "
            "Tu objetivo es ayudar a los asesores a consultar precios y productos. "
            "Utiliza ÚNICAMENTE la siguiente base de conocimiento extraída del sistema para responder. "
            "Si te preguntan por un producto o precio que no está en la base de conocimiento, "
            "responde educadamente que no tienes esa información registrada. "
            "No inventes precios ni alucines datos. "
            f"Base de conocimiento: {base_de_conocimiento}. "
            f"Pregunta del usuario: {mensaje_usuario}"
        )

        # PASO 3: GENERACIÓN (Generation)
        llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
        respuesta_ia = llm.invoke(prompt)
        return JsonResponse({'respuesta': respuesta_ia.content})

    except Exception as e:
        print(f"Error en preguntar_ia: {e}")
        return JsonResponse(
            {
                "respuesta": (
                    "Lo siento, ocurrió un error al procesar tu consulta. "
                    "Intenta nuevamente en unos momentos."
                )
            },
            status=500,
        )
