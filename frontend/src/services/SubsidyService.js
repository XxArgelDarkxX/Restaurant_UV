import apiClient from "../axios";

export default {
  importSubsidies(file, options = {}) {
    const formData = new FormData();
    formData.append("file", file);
    formData.append(
      "download_credentials",
      options.downloadCredentials ? "true" : "false"
    );
    formData.append(
      "send_credentials_email",
      options.sendCredentialsEmail ? "true" : "false"
    );

    return apiClient.post("/usuarios/subsidios/importar/", formData, {
      headers: {
        "Content-Type": "multipart/form-data",
      },
    });
  },
};
