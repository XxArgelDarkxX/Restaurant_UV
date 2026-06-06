# Sistema de Precios Subsidiados, Cupones y QR para Mesas

Este documento describe las nuevas funcionalidades implementadas en el sistema del Restaurante UV.

## 📋 Funcionalidades Implementadas

### 1. Sistema de Precios Subsidiados
Los usuarios subsidiados (estudiantes) pueden acceder a precios reducidos en el restaurante.

**Precios subsidiados:**
- **En mesa:** $2,300 COP por plato
- **Para llevar:** $3,300 COP por plato
- **Importante:** Los platos especiales NO aplican para subsidio y se cobran a precio regular

**Características:**
- Sin cargo de servicio adicional para usuarios subsidiados
- Validación automática de tipo de plato
- Advertencias cuando se seleccionan platos especiales con subsidio

### 2. Tipos de Pedido
El sistema ahora diferencia entre dos tipos de pedido:

- **🍽️ En el restaurante:** El usuario come en las instalaciones y se le asigna una mesa
- **📦 Para llevar:** El usuario recoge su pedido para llevar

**Impacto en precios subsidiados:**
- En mesa: $2,300 COP
- Para llevar: $3,300 COP (+$1,000)

### 3. Sistema de Mesas con Códigos QR

#### Generación de Códigos QR
Los códigos QR se generan usando el comando de Django management:

```bash
# Generar QR para un rango de mesas
docker compose exec backend python manage.py generar_qr_mesas --inicio 1 --fin 20

# Generar QR para una mesa específica
docker compose exec backend python manage.py generar_qr_mesas --mesa 5

# Especificar URL personalizada
docker compose exec backend python manage.py generar_qr_mesas --inicio 1 --fin 10 --url-base "https://midominio.com/menu"

# Especificar directorio de salida
docker compose exec backend python manage.py generar_qr_mesas --inicio 1 --fin 10 --output "mis_qr_codes"
```

**Parámetros disponibles:**
- `--mesa`: Número de mesa individual
- `--inicio`: Número de mesa inicial (por defecto: 1)
- `--fin`: Número de mesa final (por defecto: 20)
- `--url-base`: URL base del menú (por defecto: http://localhost:8080/menu)
- `--output`: Directorio de salida (por defecto: qr_mesas)

#### Flujo de Usuario con QR
1. Usuario escanea el código QR de su mesa
2. Es redirigido al menú con el parámetro `?mesa=N`
3. Selecciona sus platillos
4. Al pasar a "confirmar pedido", la mesa ya está asignada automáticamente
5. El sistema automáticamente marca el pedido como "En mesa" (no para llevar)

### 4. Sistema de Cupones

#### Características del Sistema de Cupones
- Cupones para comida gratis (sin importar el precio del pedido)
- Integración con sistemas externos via API
- Validación automática (activo, no usado, no expirado)
- **Incompatible con subsidio:** No se puede usar cupón y subsidio simultáneamente

#### Endpoints de API

**Validar Cupón**
```bash
POST /api/pedidos/validar_cupon/
Content-Type: application/json

{
  "codigo": "UV-ABC123456789"
}
```

**Respuesta exitosa:**
```json
{
  "valido": true,
  "mensaje": "Cupón válido: ¡Comida gratis!",
  "tipo": "almuerzo_gratis",
  "fecha_expiracion": "2026-04-07T00:00:00Z"
}
```

**Crear Cupón (para sistemas externos)**
```bash
POST /api/pedidos/crear_cupon/
Content-Type: application/json

{
  "dias_validez": 30,
  "origen_sistema": "sistema_puntos",
  "usuario_externo_id": "user123"
}
```

**Respuesta:**
```json
{
  "codigo": "UV-A1B2C3D4E5F6",
  "fecha_expiracion": "2026-04-07T12:00:00Z",
  "url_redireccion": "/menu?cupon=UV-A1B2C3D4E5F6",
  "mensaje": "Cupón creado exitosamente"
}
```

#### Integración con tu Otro Proyecto

Para integrar el sistema de cupones desde tu proyecto de puntos:

1. **Cuando el usuario alcance 1000 puntos:**
   ```javascript
   // En tu proyecto de puntos
   const response = await fetch('http://restaurante-uv.com/api/pedidos/crear_cupon/', {
     method: 'POST',
     headers: {
       'Content-Type': 'application/json',
     },
     body: JSON.stringify({
       dias_validez: 30,
       origen_sistema: 'mi_sistema_puntos',
       usuario_externo_id: userId
     })
   });
   
   const data = await response.json();
   // data.codigo = "UV-ABC123..."
   // data.url_redireccion = "/menu?cupon=UV-ABC123..."
   ```

2. **Redirigir al usuario:**
   ```javascript
   // Construir URL completa
   const urlCompleta = `http://restaurante-uv.com${data.url_redireccion}`;
   
   // Redirigir
   window.location.href = urlCompleta;
   ```

3. **El usuario será redirigido al menú con el cupón ya aplicado automáticamente**

#### Flujo de Usuario con Cupón
1. Usuario redime 1000 puntos en tu otro sistema
2. Tu sistema crea un cupón via API y redirige al usuario
3. Usuario accede al menú con `?cupon=UV-ABC123`
4. El cupón se valida automáticamente
5. Usuario selecciona cualquier platillo (sin límite de precio)
6. Al confirmar, el pedido es gratis (total = $0)

## 🔄 Flujo Completo del Sistema

### Escenario 1: Usuario Regular (Sin Subsidio, Sin Cupón)
1. Accede al menú
2. Selecciona platillos
3. Ve precios normales
4. Paga precio completo + servicio ($2,000)

### Escenario 2: Usuario Subsidiado - En Mesa
1. Escanea QR de su mesa
2. Accede al menú con mesa asignada
3. Selecciona platillos
4. Marca "Tengo subsidio estudiantil"
5. **Precio por plato:** $2,300
6. **Sin cargo de servicio**
7. Si selecciona plato especial, ese plato se cobra a precio regular

### Escenario 3: Usuario Subsidiado - Para Llevar
1. Accede al menú
2. Selecciona platillos
3. Marca "Para llevar" y "Tengo subsidio estudiantil"
4. **Precio por plato:** $3,300
5. **Sin cargo de servicio**

### Escenario 4: Usuario con Cupón
1. Redime puntos en tu otro sistema
2. Es redirigido con cupón aplicado
3. Selecciona cualquier platillo (sin restricciones de precio)
4. **Total:** $0 (gratis)
5. **Sin cargo de servicio**
6. **Nota:** No puede usar subsidio si tiene cupón activo

## 📊 Modelo de Datos

### Modelo `Cupon`
```python
- codigo: CharField(max_length=50, unique=True)  # "UV-ABC123..."
- activo: BooleanField(default=True)
- usado: BooleanField(default=False)
- tipo: CharField  # "almuerzo_gratis"
- fecha_creacion: DateTimeField
- fecha_expiracion: DateTimeField
- fecha_uso: DateTimeField(null=True)
- pedido: OneToOneField(Pedido, null=True)
- origen_sistema: CharField(blank=True)
- usuario_externo_id: CharField(blank=True)
```

### Modelo `Pedido` (actualizado)
```python
- codigo_cupon: CharField(max_length=50, blank=True)
- es_para_llevar: BooleanField(default=False)
- tiene_subsidio: BooleanField(default=False)
- mesa: ForeignKey(Mesa, null=True)
# ... otros campos existentes
```

### Modelo `Mesa`
```python
- numero: PositiveIntegerField(unique=True)
- codigo_qr: CharField(max_length=200, unique=True)
- activa: BooleanField(default=True)
```

## 🧪 Casos de Prueba

### Probar Precios Subsidiados
1. Ir a `/menu`
2. Seleccionar platillos variados (incluyendo un plato especial)
3. Ir a `/pedidos`
4. Marcar "Tengo subsidio estudiantil"
5. **Verificar:** Precios normales cambian a $2,300, platos especiales mantienen precio original
6. Marcar "Para llevar"
7. **Verificar:** Precios subsidiados cambian a $3,300

### Probar Sistema de Mesas
1. Ir a `/menu?mesa=5`
2. Seleccionar platillos
3. Ir a `/pedidos`
4. **Verificar:** Aparece "Mesa asignada: Mesa #5"
5. **Verificar:** Checkbox "Para llevar" está desmarcado y al marcarlo, la mesa desaparece

### Probar Sistema de Cupones
1. Crear un cupón manualmente en Django shell:
   ```python
   from restaurante.pedidos.models import Cupon
   cupon = Cupon.crear_cupon(dias_validez=30, origen_sistema="prueba")
   print(cupon.codigo)  # UV-ABC123...
   ```
2. Ir a `/menu?cupon=UV-ABC123...`
3. **Verificar:** Aparece notificación "¡Cupón aplicado!"
4. Seleccionar platillos
5. Ir a `/pedidos`
6. **Verificar:** Total = $0, mensaje de cupón válido
7. Confirmar pedido
8. **Verificar:** En admin, el cupón aparece como "usado"

### Probar Incompatibilidad Cupón + Subsidio
1. Ir a `/menu?cupon=UV-ABC123...`
2. Seleccionar platillos
3. Ir a `/pedidos`
4. Intentar marcar "Tengo subsidio estudiantil"
5. **Verificar:** Aparece advertencia, no permite activar subsidio con cupón activo

## 🚀 Endpoints API Actualizados

### POST `/api/pedidos/resumen/`
**Payload actualizado:**
```json
{
  "detalles": [
    {"item": 1, "cantidad": 2},
    {"item": 2, "cantidad": 1}
  ],
  "tiene_subsidio": true,
  "es_para_llevar": false,
  "codigo_cupon": "UV-ABC123...",
  "mesa": 5
}
```

**Respuesta:**
```json
{
  "items": [...],
  "subtotal": 4600,
  "servicio": 0,
  "total": 4600,
  "tiene_subsidio": true,
  "es_para_llevar": false,
  "mesa": 5,
  "cupon_aplicado": false,
  "mensaje_cupon": "",
  "advertencia": "",
  "info_subsidio": {
    "activo": true,
    "precio_en_mesa": 2300,
    "precio_para_llevar": 3300,
    "nota": "El subsidio no aplica a platos especiales"
  },
  "metodos_pago": [...]
}
```

### POST `/api/pedidos/`
**Payload actualizado:**
```json
{
  "nombre_cliente": "Juan Pérez",
  "correo_contacto": "juan@ejemplo.com",
  "telefono_contacto": "3001234567",
  "es_para_llevar": false,
  "tiene_subsidio": true,
  "codigo_cupon": "",
  "mesa": 5,
  "metodo_pago": "efectivo",
  "detalles": [
    {"item": 1, "cantidad": 2}
  ]
}
```

## 🔐 Seguridad y Consideraciones

### Producción
- **API de cupones:** En producción, agregar autenticación con API key al endpoint `crear_cupon/`
- **Validación de subsidio:** Implementar verificación con base de datos oficial de estudiantes
- **QR codes:** Usar HTTPS en URLs de producción
- **Logs:** Auditoría de uso de cupones y subsidios

### Mejoras Futuras Sugeridas
- Sistema de notificaciones cuando se usa un cupón
- Dashboard de analytics para cupones (tasa de uso, expiración, etc.)
- Límite de usos por cupón (ej: usar 3 veces)
- Cupones con descuento porcentual (no solo gratis)
- Validación de subsidio con API universitaria
- Sistema de reservas de mesa via QR

## 📞 Soporte

Para dudas sobre la implementación, consulta:
- Modelos: `restaurante/pedidos/models.py`
- Serializers: `restaurante/pedidos/api/serializers/pedidos.py`
- Views: `restaurante/pedidos/api/views/pedidos.py`
- Frontend Menu: `frontend/src/views/MenuView.vue`
- Frontend Pedidos: `frontend/src/views/PedidosView.vue`
- Comando QR: `restaurante/mesas/management/commands/generar_qr_mesas.py`
