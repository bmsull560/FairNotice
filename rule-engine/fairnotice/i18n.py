"""Simple localization helper for receipt content."""

from __future__ import annotations


class Locale:
    """A tiny translation table keyed by language code."""

    def __init__(self, language: str = "en") -> None:
        self.language = language
        self._table = {
            "en": {
                "cobra.answer": "You must elect COBRA continuation coverage within 60 days of receiving your employer's election notice.",
                "cobra.next.confirm_address": "Confirm your employer has your current address.",
                "cobra.next.watch_notice": "Watch for the COBRA election notice (arrives within 14 days of plan administrator notification).",
                "cobra.next.elect": "Elect COBRA within 60 days of the notice date.",
                "cobra.next.pay_premium": "Pay the initial premium within 45 days of electing COBRA.",
                "cobra.consequence.miss": "If you miss the COBRA election deadline, you forfeit continuation coverage permanently for this qualifying event. You may still be eligible for ACA marketplace coverage or Medicaid.",
                "snap.answer": "You appear eligible for SNAP benefits based on your household income. Apply promptly to begin receiving benefits.",
                "snap.next.apply": "Apply for SNAP through your state benefits portal.",
                "snap.next.interview": "Complete a SNAP eligibility interview when contacted.",
                "snap.next.verification": "Submit requested income and identity verification documents within 30 days.",
                "snap.consequence.miss": "If you delay applying, you may lose benefits for the period before your application date.",
                "ui.answer": "You should file for unemployment insurance benefits as soon as possible after your job ends.",
                "ui.next.file_claim": "File your initial unemployment claim with the state workforce agency.",
                "ui.next.weekly_claim": "Continue filing weekly claims while you are unemployed and eligible.",
                "ui.next.work_search": "Document your work-search activities as required by state rules.",
                "ui.consequence.miss": "Waiting to file may reduce or delay your benefit payments.",
                "reliance.protected": "You may rely on this answer for penalty and deadline purposes. If this answer is materially incorrect and you reasonably followed it, you will receive a correction period and will not be assessed penalties.",
                "reliance.partial": "This answer includes conclusions that are guidance or predictions. Only the binding-law portions carry reliance protection.",
                "ein.answer": "Apply for an Employer Identification Number (EIN) from the IRS before paying your first employee.",
            },
            "es": {
                "cobra.answer": "Usted debe elegir la cobertura COBRA dentro de 60 días de recibir el aviso de elección de su empleador.",
                "cobra.next.confirm_address": "Confirme que su empleador tiene su dirección actual.",
                "cobra.next.watch_notice": "Esté atento al aviso de elección de COBRA (llega dentro de los 14 días siguientes a la notificación del administrador del plan).",
                "cobra.next.elect": "Elija COBRA dentro de los 60 días posteriores a la fecha del aviso.",
                "cobra.next.pay_premium": "Pague la prima inicial dentro de los 45 días posteriores a elegir COBRA.",
                "cobra.consequence.miss": "Si pierde la fecha límite de elección de COBRA, perderá permanentemente la cobertura de continuación para este evento calificante. Aún puede ser elegible para la cobertura del mercado de ACA o Medicaid.",
                "snap.answer": "Parece elegible para beneficios de SNAP según los ingresos de su hogar. Solicite con prontitud para comenzar a recibir beneficios.",
                "snap.next.apply": "Solicite SNAP a través del portal de beneficios de su estado.",
                "snap.next.interview": "Complete una entrevista de elegibilidad de SNAP cuando lo contacten.",
                "snap.next.verification": "Envíe los documentos de verificación de ingresos e identidad solicitados dentro de los 30 días.",
                "snap.consequence.miss": "Si retrasa la solicitud, puede perder beneficios por el período anterior a la fecha de su solicitud.",
                "ui.answer": "Debe solicitar los beneficios de seguro de desempleo lo antes posible después de que termine su empleo.",
                "ui.next.file_claim": "Presente su solicitud inicial de desempleo ante la agencia estatal de mano de obra.",
                "ui.next.weekly_claim": "Continúe presentando solicitudes semanales mientras esté desempleado y elegible.",
                "ui.next.work_search": "Documente sus actividades de búsqueda de trabajo según lo requieren las reglas estatales.",
                "ui.consequence.miss": "Esperar para solicitar puede reducir o retrasar sus pagos de beneficios.",
                "reliance.protected": "Puede confiar en esta respuesta para fines de penalización y plazo. Si esta respuesta es materialmente incorrecta y usted la siguió de buena fe, recibirá un período de corrección y no se le evaluarán penalidades.",
                "reliance.partial": "Esta respuesta incluye conclusiones que son orientaciones o predicciones. Solo las partes de ley vinculante tienen protección de confianza.",
                "ein.answer": "Solicite un Número de Identificación Patronal (EIN) del IRS antes de pagar a su primer empleado.",
            },
        }

    def get(self, key: str, fallback: str | None = None) -> str:
        return self._table.get(self.language, {}).get(
            key, fallback or self._table["en"].get(key, key)
        )
