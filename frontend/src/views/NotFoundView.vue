<template>
  <div class="not-found-container">
    <div class="not-found-content">
      <h1 class="error-code">404</h1>
      <h2>Página no encontrada</h2>
      <p>La página que buscas no existe o ha sido removida.</p>
      <router-link to="/dashboard" class="btn btn-primary">
        Volver al inicio
      </router-link>
    </div>
  </div>
</template>

<script>
export default {
  name: "NotFoundView",
};
</script>

<style scoped>
.not-found-container {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 100vh;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.not-found-content {
  text-align: center;
  background: white;
  border-radius: 8px;
  padding: 3rem;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.2);
}

.error-code {
  font-size: 5rem;
  margin: 0;
  color: #667eea;
  font-weight: 800;
}

.not-found-content h2 {
  margin: 0.5rem 0 1rem 0;
  color: #333;
  font-size: 1.5rem;
}

.not-found-content p {
  color: #666;
  margin-bottom: 2rem;
}

.btn {
  display: inline-block;
  padding: 0.75rem 2rem;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  text-decoration: none;
  border-radius: 4px;
  font-weight: 600;
  transition: transform 0.3s ease;
}

.btn:hover {
  transform: translateY(-2px);
}

@media (max-width: 480px) {
  .not-found-content {
    padding: 2rem;
  }

  .error-code {
    font-size: 3rem;
  }

  .not-found-content h2 {
    font-size: 1.25rem;
  }
}
</style>
