package com.qshield.backend;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.content;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.method;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.requestTo;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withBadRequest;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withServerError;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withSuccess;

import com.qshield.backend.inference.ComposeRequest;
import com.qshield.backend.inference.InferenceClient;
import com.qshield.backend.inference.InferenceException;
import java.util.List;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpMethod;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.test.web.client.MockRestServiceServer;
import org.springframework.web.client.RestClient;

/** Wire format of calls to the sidecar's /v1 paths. */
class InferenceClientTest {

    MockRestServiceServer server;
    InferenceClient client;

    @BeforeEach
    void setUp() {
        var builder = RestClient.builder().baseUrl("http://sidecar:8001");
        server = MockRestServiceServer.bindTo(builder).build();
        client = new InferenceClient(builder.build());
    }

    @Test
    void health() {
        server.expect(requestTo("http://sidecar:8001/v1/health"))
                .andRespond(withSuccess("{\"status\":\"ok\",\"components\":{}}", MediaType.APPLICATION_JSON));
        assertThat(client.health().get("status").asText()).isEqualTo("ok");
        server.verify();
    }

    @Test
    void emlIsSentAsMultipartFieldEml() {
        server.expect(requestTo("http://sidecar:8001/v1/analyze"))
                .andExpect(method(HttpMethod.POST))
                .andExpect(content().contentTypeCompatibleWith(MediaType.MULTIPART_FORM_DATA))
                .andExpect(content().string(org.hamcrest.Matchers.containsString("name=\"eml\"; filename=\"a.eml\"")))
                .andRespond(withSuccess("{\"email\":{},\"results\":{}}", MediaType.APPLICATION_JSON));
        client.analyzeEml("From: x\r\n\r\nhi".getBytes(), "a.eml");
        server.verify();
    }

    @Test
    void extractImagesDecodesBase64() {
        server.expect(requestTo("http://sidecar:8001/v1/extract-images"))
                .andExpect(content().contentTypeCompatibleWith(MediaType.MULTIPART_FORM_DATA))
                .andRespond(withSuccess("{\"images\":[{\"filename\":\"q.png\",\"contentType\":\"image/png\",\"dataBase64\":\"AAEC\"}]}",
                        MediaType.APPLICATION_JSON));
        var imgs = client.extractImages(new byte[] {1}, "a.eml");
        assertThat(imgs).hasSize(1);
        assertThat(imgs.get(0).data()).containsExactly(0, 1, 2);
        server.verify();
    }

    @Test
    void composeIsSentAsJson() {
        server.expect(requestTo("http://sidecar:8001/v1/analyze"))
                .andExpect(content().contentTypeCompatibleWith(MediaType.APPLICATION_JSON))
                .andExpect(content().json("{\"bodyText\":\"hello\",\"images\":[{\"dataBase64\":\"AA==\"}]}"))
                .andRespond(withSuccess("{\"email\":{},\"results\":{}}", MediaType.APPLICATION_JSON));
        client.analyzeCompose(new ComposeRequest(null, null, "hello",
                List.of(new ComposeRequest.Image(null, null, "AA=="))));
        server.verify();
    }

    @Test
    void errorsAreMapped() {
        server.expect(requestTo("http://sidecar:8001/v1/analyze")).andRespond(withBadRequest().body("bad"));
        assertThatThrownBy(() -> client.analyzeCompose(new ComposeRequest(null, null, "x", null)))
                .isInstanceOf(InferenceException.class)
                .extracting(e -> ((InferenceException) e).status()).isEqualTo(HttpStatus.BAD_REQUEST);
        server.reset();
        server.expect(requestTo("http://sidecar:8001/v1/health")).andRespond(withServerError());
        assertThatThrownBy(client::health)
                .extracting(e -> ((InferenceException) e).status()).isEqualTo(HttpStatus.BAD_GATEWAY);
    }
}
