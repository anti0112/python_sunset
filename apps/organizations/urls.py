"""URL организаций."""
from django.urls import path

from . import api, views

urlpatterns = [
    path("orgs/", views.orgs_page, name="orgs"),
    path("api/orgs", api.index, name="api_orgs"),
    path("api/orgs/options", api.options, name="api_orgs_options"),
    path("api/orgs/<int:oid>", api.detail, name="api_org"),
    path("api/orgs/<int:oid>/members", api.add_member, name="api_org_member_add"),
    path("api/orgs/<int:oid>/members/<int:uid>", api.update_member, name="api_org_member"),
    path("api/orgs/<int:oid>/members/<int:uid>/remove", api.remove_member, name="api_org_member_remove"),
    path("api/orgs/<int:oid>/classes/<int:cid>/transfer", api.transfer_class, name="api_org_class_transfer"),
    path("api/orgs/<int:oid>/archive", api.archive, name="api_org_archive"),
    path("api/orgs/<int:oid>/restore", api.restore, name="api_org_restore"),
]
