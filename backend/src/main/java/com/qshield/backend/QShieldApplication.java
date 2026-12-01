package com.qshield.backend;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.context.properties.ConfigurationPropertiesScan;

@SpringBootApplication
@ConfigurationPropertiesScan
public class QShieldApplication {
    public static void main(String[] args) {
        SpringApplication.run(QShieldApplication.class, args);
    }
}
