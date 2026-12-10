CREATE TABLE IF NOT EXISTS cs_models (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    model_code VARCHAR(64) NOT NULL,
    model_name VARCHAR(100) NOT NULL,
    provider VARCHAR(50) NOT NULL,
    model_id VARCHAR(100) NOT NULL,
    capabilities JSON NOT NULL,
    status_code VARCHAR(20) NOT NULL DEFAULT 'active',
    sort_order INT NOT NULL DEFAULT 0,
    is_default TINYINT(1) NOT NULL DEFAULT 0,
    config_payload JSON NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uk_cs_models_code (model_code),
    KEY idx_cs_models_status_sort (status_code, sort_order)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='客服模型注册表';

CREATE TABLE IF NOT EXISTS cs_memories (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    user_id BIGINT UNSIGNED NOT NULL,
    memory_type VARCHAR(20) NOT NULL,
    memory_key VARCHAR(100) NOT NULL,
    memory_value TEXT NOT NULL,
    source_session_id BIGINT UNSIGNED NULL,
    confidence DECIMAL(5,4) NOT NULL DEFAULT 1.0000,
    status_code VARCHAR(20) NOT NULL DEFAULT 'active',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uk_cs_memories_user_key (user_id, memory_type, memory_key),
    KEY idx_cs_memories_user_status (user_id, status_code),
    CONSTRAINT fk_cs_memories_user FOREIGN KEY (user_id) REFERENCES users (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='客服长期记忆';

CREATE TABLE IF NOT EXISTS cs_tool_definitions (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    tool_code VARCHAR(64) NOT NULL,
    tool_name VARCHAR(100) NOT NULL,
    description VARCHAR(500) NOT NULL,
    input_schema JSON NOT NULL,
    handler_type VARCHAR(20) NOT NULL,
    endpoint VARCHAR(500) NULL,
    timeout_ms INT NOT NULL DEFAULT 3000,
    status_code VARCHAR(20) NOT NULL DEFAULT 'active',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uk_cs_tool_definitions_code (tool_code),
    KEY idx_cs_tool_definitions_status (status_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='客服工具注册表';
