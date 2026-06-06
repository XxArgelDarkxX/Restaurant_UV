from rest_framework.routers import DefaultRouter
from restaurante.menu.api.views.menu import MenuDiaViewSet
from restaurante.mesas.api.views.mesas import MesaViewSet
from restaurante.pedidos.api.views.pedidos import PedidoViewSet
from restaurante.pagos.api.views.pagos import PagoViewSet
from restaurante.reportes.api.views.reportes import ReporteViewSet

router = DefaultRouter()
router.register("menu", MenuDiaViewSet, basename="menu")
router.register("mesas", MesaViewSet, basename="mesas")
router.register("pedidos", PedidoViewSet, basename="pedidos")
router.register("pagos", PagoViewSet, basename="pagos")
router.register("reportes", ReporteViewSet, basename="reportes")

urlpatterns = router.urls
