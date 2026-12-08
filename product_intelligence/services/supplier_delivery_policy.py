from django.conf import settings


class SupplierDeliveryPolicyService:

    def __init__(
        self,
        preferred_maximum_days=None,
        absolute_maximum_days=None,
        slow_score_penalty=None,
        priority_maximum_days=None,
    ):
        if preferred_maximum_days is None:
            preferred_maximum_days = settings.SUPPLIER_PREFERRED_MAXIMUM_DAYS

        if absolute_maximum_days is None:
            absolute_maximum_days = settings.SUPPLIER_ABSOLUTE_MAXIMUM_DAYS

        if slow_score_penalty is None:
            slow_score_penalty = settings.SUPPLIER_SLOW_SCORE_PENALTY

        if priority_maximum_days is None:
            priority_maximum_days = settings.SUPPLIER_PRIORITY_MAXIMUM_DAYS

        if (
            preferred_maximum_days
            > priority_maximum_days
        ):
            raise ValueError(
                (
                    "Le délai préféré ne peut pas "
                    "dépasser le délai prioritaire."
                )
            )

        if (
            priority_maximum_days
            > absolute_maximum_days
        ):
            raise ValueError(
                (
                    "Le délai prioritaire ne peut pas "
                    "dépasser le délai maximum."
                )
            )

        self.preferred_maximum_days = (
            preferred_maximum_days
        )

        self.priority_maximum_days = (
            priority_maximum_days
        )

        self.absolute_maximum_days = (
            absolute_maximum_days
        )

        self.slow_score_penalty = (
            slow_score_penalty
        )

    def evaluate(
        self,
        shipping_days,
    ):
        if shipping_days is None:
            return {
                "status": "incomplete",
                "reason": (
                    "Délai de livraison manquant."
                ),
                "score_penalty": None,
            }

        if (
            shipping_days
            > self.absolute_maximum_days
        ):
            return {
                "status": "rejected",
                "reason": (
                    "Délai de livraison de "
                    f"{shipping_days} jours "
                    "supérieur au maximum accepté "
                    f"de {self.absolute_maximum_days} "
                    "jours."
                ),
                "score_penalty": None,
            }

        if (
            shipping_days
            > self.priority_maximum_days
        ):
            return {
                "status": "fallback",
                "reason": (
                    "Délai de livraison de "
                    f"{shipping_days} jours : "
                    "offre de repli uniquement."
                ),
                "score_penalty": (
                    self.slow_score_penalty
                ),
            }

        if (
            shipping_days
            > self.preferred_maximum_days
        ):
            return {
                "status": "slow",
                "reason": (
                    "Délai de livraison de "
                    f"{shipping_days} jours "
                    "supérieur au délai préféré "
                    f"de {self.preferred_maximum_days} "
                    "jours."
                ),
                "score_penalty": (
                    self.slow_score_penalty
                ),
            }

        return {
            "status": "accepted",
            "reason": "",
            "score_penalty": 0,
        }
