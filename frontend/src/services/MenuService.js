import apiClient from "../axios";

const MenuService = {
  getLatestMenu() {
    return apiClient.get("menu/latest/");
  },

  importMenuImage(image) {
    const formData = new FormData();
    formData.append("image", image);

    return apiClient.post("menu/import-image/", formData, {
      headers: {
        "Content-Type": "multipart/form-data",
      },
    });
  },

  publishMenu(menuId, payload) {
    return apiClient.post(`menu/${menuId}/publish/`, payload);
  },
};

export default MenuService;
