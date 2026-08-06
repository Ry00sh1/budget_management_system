from django.shortcuts import render
from django.views import View
from django.http import HttpResponse

import json

from budgets.models import Budget

class BudgetView(View):

    def get(self, request):
        queryset = Budget.objects.all()

        budgets = []

        return HttpResponse(queryset)

    def post(self):
        pass