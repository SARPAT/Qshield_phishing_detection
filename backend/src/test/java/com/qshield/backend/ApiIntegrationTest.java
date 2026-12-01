package com.qshield.backend;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.multipart;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.options;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.content;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.header;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.qshield.backend.inference.ComposeRequest;
import com.qshield.backend.inference.InferenceClient;
import com.qshield.backend.inference.InferenceException;
import com.qshield.backend.scan.ScanRepository;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Base64;
import java.util.List;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.mock.web.MockMultipartFile;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;

/** Full /api surface against H2 with the inference sidecar mocked. */
@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles({"h2", "test"})
class ApiIntegrationTest {

    static final byte[] PNG = Base64.getDecoder().decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==");

    @TempDir
    static Path samples;

    @DynamicPropertySource
    static void props(DynamicPropertyRegistry r) throws Exception {
        Files.writeString(samples.resolve("index.json"), """
            [{"name":"v1_qr_phish_01.eml","variant":"V1","label":"phishing","description":"QR image"},
             {"name":"missing.eml","variant":"V0","label":"legitimate","description":"not on disk"}]""");
        Files.write(samples.resolve("v1_qr_phish_01.eml"), Fixtures.emlWithImage(PNG));
        Files.writeString(samples.resolve("secret.eml"), "not listed");
        r.add("qshield.samples-dir", samples::toString);
    }

    @Autowired MockMvc mvc;
    @Autowired ObjectMapper json;
    @Autowired ScanRepository repo;
    @MockitoBean InferenceClient inference;

    @BeforeEach
    void clean() {
        repo.deleteAll();
    }

    @Test
    void uploadEmlStoresScanAndImage() throws Exception {
        when(inference.analyzeEml(any(), anyString()))
                .thenReturn(Fixtures.analyzeResponse("Scan to verify", "legitimate", 0.2, "phishing", 0.93));
        when(inference.extractImages(any(), anyString()))
                .thenReturn(List.of(new InferenceClient.EmailImage("qr.png", "image/png", PNG)));
        var file = new MockMultipartFile("eml", "a.eml", "message/rfc822", Fixtures.emlWithImage(PNG));

        String body = mvc.perform(multipart("/api/scans").file(file))
                .andExpect(status().isCreated())
                .andExpect(header().exists("Location"))
                .andExpect(jsonPath("$.source").value("upload"))
                .andExpect(jsonPath("$.verdict").value("phishing"))
                .andExpect(jsonPath("$.score").value(0.93))
                .andExpect(jsonPath("$.textOnlyVerdict").value("legitimate"))
                .andExpect(jsonPath("$.email.subject").value("Scan to verify"))
                .andExpect(jsonPath("$.results.C4.qr_codes[0].decoder").value("zxing-cpp"))
                .andExpect(jsonPath("$.results.C1.segments[1].score").isEmpty())
                .andReturn().getResponse().getContentAsString();
        String id = json.readTree(body).get("id").asText();

        mvc.perform(get("/api/scans/" + id)).andExpect(status().isOk())
                .andExpect(jsonPath("$.results.C2.config").value("C2"));
        mvc.perform(get("/api/scans/" + id + "/images/0"))
                .andExpect(status().isOk())
                .andExpect(content().contentType(MediaType.IMAGE_PNG))
                .andExpect(header().string("X-Content-Type-Options", "nosniff"))
                .andExpect(content().bytes(PNG));
        mvc.perform(get("/api/scans/" + id + "/images/1")).andExpect(status().isNotFound());
    }

    @Test
    void composeJsonStoresDecodedImages() throws Exception {
        when(inference.analyzeCompose(any(ComposeRequest.class)))
                .thenReturn(Fixtures.analyzeResponse("Hi", "legitimate", 0.1, "legitimate", 0.1));
        String req = """
            {"subject":"Hi","sender":"a@b.example","bodyText":"hello",
             "images":[{"filename":"x.png","contentType":"image/png","dataBase64":"data:image/png;base64,%s"}]}"""
                .formatted(Base64.getEncoder().encodeToString(PNG));
        String body = mvc.perform(post("/api/scans").contentType(MediaType.APPLICATION_JSON).content(req))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.source").value("compose"))
                .andReturn().getResponse().getContentAsString();
        String id = json.readTree(body).get("id").asText();
        mvc.perform(get("/api/scans/" + id + "/images/0")).andExpect(content().bytes(PNG));
    }

    @Test
    void composeValidation() throws Exception {
        mvc.perform(post("/api/scans").contentType(MediaType.APPLICATION_JSON).content("{\"subject\":\"x\"}"))
                .andExpect(status().isBadRequest());
    }

    @Test
    void historyStatsAndFilter() throws Exception {
        when(inference.analyzeCompose(any(ComposeRequest.class)))
                .thenReturn(Fixtures.analyzeResponse("rescued", "legitimate", 0.2, "phishing", 0.9))
                .thenReturn(Fixtures.analyzeResponse("both", "phishing", 0.8, "phishing", 0.8))
                .thenReturn(Fixtures.analyzeResponse("clean", "legitimate", 0.1, "legitimate", 0.1));
        for (int i = 0; i < 3; i++) {
            mvc.perform(post("/api/scans").contentType(MediaType.APPLICATION_JSON).content("{\"bodyText\":\"x\"}"))
                    .andExpect(status().isCreated());
            Thread.sleep(5);
        }
        mvc.perform(get("/api/scans"))
                .andExpect(jsonPath("$.total").value(3))
                .andExpect(jsonPath("$.items[0].subject").value("clean"))
                .andExpect(jsonPath("$.items[0].results").doesNotExist());
        mvc.perform(get("/api/scans?verdict=phishing&size=1"))
                .andExpect(jsonPath("$.total").value(2))
                .andExpect(jsonPath("$.size").value(1))
                .andExpect(jsonPath("$.items.length()").value(1));
        mvc.perform(get("/api/scans?verdict=bogus")).andExpect(status().isBadRequest());
        mvc.perform(get("/api/stats"))
                .andExpect(jsonPath("$.totalScans").value(3))
                .andExpect(jsonPath("$.phishing").value(2))
                .andExpect(jsonPath("$.legitimate").value(1))
                .andExpect(jsonPath("$.rescuedByVisual").value(1))
                .andExpect(jsonPath("$.byDay[0].phishing").value(2))
                .andExpect(jsonPath("$.byDay[0].legitimate").value(1));
    }

    @Test
    void unknownScanIs404() throws Exception {
        mvc.perform(get("/api/scans/00000000-0000-0000-0000-000000000000")).andExpect(status().isNotFound());
    }

    @Test
    void samplesListAndScan() throws Exception {
        when(inference.analyzeEml(any(), eq("v1_qr_phish_01.eml")))
                .thenReturn(Fixtures.analyzeResponse("Scan to verify", "legitimate", 0.2, "phishing", 0.93));
        when(inference.extractImages(any(), anyString()))
                .thenThrow(new InferenceException(HttpStatus.BAD_GATEWAY, "boom", null));
        mvc.perform(get("/api/samples"))
                .andExpect(jsonPath("$.length()").value(1))
                .andExpect(jsonPath("$[0].variant").value("V1"));
        mvc.perform(post("/api/samples/v1_qr_phish_01.eml/scan"))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.source").value("sample"));
        mvc.perform(post("/api/samples/secret.eml/scan")).andExpect(status().isNotFound());
        mvc.perform(post("/api/samples/..%2Findex.json/scan")).andExpect(status().is4xxClientError());
    }

    @Test
    void sidecarDownMapsTo503AndHealthDegrades() throws Exception {
        var down = new InferenceException(HttpStatus.SERVICE_UNAVAILABLE, "inference service unreachable", null);
        when(inference.analyzeCompose(any(ComposeRequest.class))).thenThrow(down);
        when(inference.health()).thenThrow(down);
        mvc.perform(post("/api/scans").contentType(MediaType.APPLICATION_JSON).content("{\"bodyText\":\"x\"}"))
                .andExpect(status().isServiceUnavailable())
                .andExpect(jsonPath("$.error").value("inference service unreachable"));
        mvc.perform(get("/api/health"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.status").value("DEGRADED"));
        assertThat(repo.count()).isZero();
    }

    @Test
    void healthIncludesSidecar() throws Exception {
        JsonNode h = json.readTree("{\"status\":\"ok\",\"components\":{\"text\":\"tfidf_lr\"}}");
        when(inference.health()).thenReturn(h);
        mvc.perform(get("/api/health"))
                .andExpect(jsonPath("$.status").value("UP"))
                .andExpect(jsonPath("$.inference.components.text").value("tfidf_lr"));
    }

    @Test
    void corsAllowsViteDevServer() throws Exception {
        mvc.perform(options("/api/scans")
                        .header("Origin", "http://localhost:5173")
                        .header("Access-Control-Request-Method", "POST"))
                .andExpect(status().isOk())
                .andExpect(header().string("Access-Control-Allow-Origin", "http://localhost:5173"));
    }
}
