from product_intelligence.models import ProductIdea, ProductOpportunity
from product_intelligence.services.opportunity_ai_recommendation_runner import OpportunityAIRecommendationRunner
from product_intelligence.services.product_idea_manual_analysis import ProductIdeaManualAnalysisService
from product_intelligence.services.product_idea_selection import ProductIdeaSelectionService


class ProductIdeaNightlyOrchestratorService:

    @classmethod
    def get_pending_opportunities(cls):
        return ProductOpportunity.objects.filter(status="review").filter(__import__("django.db.models", fromlist=["Q"]).Q(ai_recommendation__isnull=True) | __import__("django.db.models", fromlist=["Q"]).Q(ai_recommendation__decision="study") | __import__("django.db.models", fromlist=["Q"]).Q(ai_recommendation__decision="recommend", category__isnull=True)).order_by("pk")

    @classmethod
    def retry_pending_opportunities(cls):
        from product_intelligence.services.opportunity_study_completion import OpportunityStudyCompletionService
        results = {"processed": [], "failures": []}
        for opportunity in cls.get_pending_opportunities():
            try:
                recommendation = getattr(opportunity, "ai_recommendation", None)
                if recommendation is None:
                    recommendation = OpportunityAIRecommendationRunner.run_with_openai(opportunity)
                if recommendation.decision == "recommend" and opportunity.category_id is None:
                    from products.services.opportunity_category_assignment import OpportunityCategoryAssignmentService
                    assigned = OpportunityCategoryAssignmentService.assign(opportunity, recommendation.category_path, recommendation.category_reason)
                    if not assigned:
                        raise ValueError("Categorisation automatique impossible pour opportunite recommandee")
                OpportunityStudyCompletionService.run(opportunity, recommendation)
                results["processed"].append(opportunity.pk)
            except Exception as exc:
                results["failures"].append({"opportunity_id": opportunity.pk, "error": str(exc)})
        return results

    @classmethod
    def run(
        cls,
        idea_id=None,
        selection_service=ProductIdeaSelectionService,
        analysis_service=ProductIdeaManualAnalysisService,
    ):
        retry_results = cls.retry_pending_opportunities() if idea_id is None else {"processed": [], "failures": []}


        generated_idea_ids = []
        succeeded_ids = []
        failed_ids = []
        failures = []
        analysis_reports = []
        recommendation_reports = []


        processed_idea_ids = set()
        cycle_opportunity_ids = set()
        generation_count = 0

        while True:
            ideas = ProductIdea.objects.filter(status__in=["proposed", "selected"])
            if idea_id is not None:
                ideas = ideas.filter(pk=idea_id)
            ideas = ideas.order_by("-idea_score", "created_at", "pk")

            if not ideas.exclude(pk__in=processed_idea_ids).exists():
                if idea_id is not None or retry_results["failures"] or (generation_count >= 3 or len(generated_idea_ids) >= 5):
                    break
                if ProductIdea.objects.filter(status="proposed").exists():
                    break
                from product_intelligence.services.product_idea_generation import ProductIdeaGenerationService
                existing_ids = set(ProductIdea.objects.values_list("pk", flat=True))
                generation_count += 1
                ProductIdeaGenerationService.generate(max_ideas=5 - len(generated_idea_ids))
                new_ids = list(ProductIdea.objects.exclude(pk__in=existing_ids).order_by("pk").values_list("pk", flat=True))
                generated_idea_ids.extend(new_ids)
                if not new_ids:
                    continue
                ideas = ProductIdea.objects.filter(pk__in=new_ids).order_by("-idea_score", "created_at", "pk")

            pending_ids = list(ideas.values_list("pk", flat=True))
            if not any(pk not in processed_idea_ids for pk in pending_ids):
                if idea_id is not None or (generation_count >= 3 or len(generated_idea_ids) >= 5) or retry_results["failures"]:
                    break
                if ProductIdea.objects.filter(status="proposed").exists():
                    break
                continue

            for idea in ideas:
                if idea.pk in processed_idea_ids:
                    continue
                processed_idea_ids.add(idea.pk)
                try:
                    selected_idea = selection_service.select(
                        idea,
                        selection_source="automatic",
                    )
                except Exception as exc:
                    failed_ids.append(idea.pk)
                    failures.append({
                        "product_idea_id": idea.pk,
                        "stage": "selection",
                        "error": str(exc),
                    })
                    continue

                try:
                    analysis_result = analysis_service.run(
                        product_idea=selected_idea,
                    )
                except Exception as exc:
                    failed_ids.append(selected_idea.pk)
                    failures.append({
                        "product_idea_id": selected_idea.pk,
                        "stage": "analysis",
                        "error": str(exc),
                    })
                    continue

                if isinstance(analysis_result, dict):
                    analysis_reports.append(analysis_result)
                    for opportunity_id in analysis_result.get("processed_opportunity_ids", []):
                        try:
                            opportunity = ProductOpportunity.objects.get(pk=opportunity_id, status="review")
                            recommendation = OpportunityAIRecommendationRunner.run_with_openai(opportunity)
                            from product_intelligence.services.opportunity_study_completion import OpportunityStudyCompletionService
                            OpportunityStudyCompletionService.run(opportunity, recommendation)
                            recommendation_reports.append({"opportunity_id": opportunity_id, "status": "completed"})
                        except Exception as exc:
                            failures.append({"product_idea_id": selected_idea.pk, "opportunity_id": opportunity_id, "stage": "ai_recommendation", "error": str(exc)})
                succeeded_ids.append(selected_idea.pk)

            for report in analysis_reports:
                cycle_opportunity_ids.update(report.get("processed_opportunity_ids", []))

            recommended_count = ProductOpportunity.objects.filter(
                pk__in=cycle_opportunity_ids,
                status="review",
                ai_recommendation__decision="recommend",
            ).count()
            if idea_id is not None or recommended_count >= 5:
                break
            if ProductIdea.objects.filter(status__in=["proposed", "selected"]).exclude(pk__in=processed_idea_ids).exists():
                continue
            if (generation_count >= 3 or len(generated_idea_ids) >= 5):
                break


        return {
            "retry_results": retry_results,
            "succeeded_ids": succeeded_ids,
            "failed_ids": failed_ids,
            "failures": failures,
            "generated_idea_ids": generated_idea_ids,
            "analysis_reports": analysis_reports,
            "recommendation_reports": recommendation_reports,
        }
