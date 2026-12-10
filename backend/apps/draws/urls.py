from django.urls import path
from .views import (
    DrawReadinessView, RunDrawView, PublishDrawView, AdminDrawDetailView,
    PublicWinnersView, PublicDrawResultView, ClaimWinnerView,
    AdminWinnerListView, MarkPrizeGivenView,
)

urlpatterns = [
    path('readiness/<int:campaign_id>/', DrawReadinessView.as_view(), name='draw-readiness'),
    path('run/<int:campaign_id>/', RunDrawView.as_view(), name='draw-run'),
    path('publish/<int:campaign_id>/', PublishDrawView.as_view(), name='draw-publish'),
    path('admin/winners/', AdminWinnerListView.as_view(), name='draw-admin-winners'),
    path('admin/claims/<int:winner_id>/give/', MarkPrizeGivenView.as_view(), name='draw-admin-prize-given'),
    path('admin/<int:campaign_id>/', AdminDrawDetailView.as_view(), name='draw-admin-detail'),
    path('claims/<int:winner_id>/claim/', ClaimWinnerView.as_view(), name='draw-claim-winner'),
    path('public/result/<int:campaign_id>/', PublicDrawResultView.as_view(), name='draw-public-result'),
    path('public/winners/', PublicWinnersView.as_view(), name='public-winners'),
]
