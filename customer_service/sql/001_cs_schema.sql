CREATE TABLE IF NOT EXISTS cs_sessions (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    session_no VARCHAR(40) NOT NULL,
    user_id BIGINT UNSIGNED NOT NULL,
    model_code VARCHAR(64) NULL,
    status_code VARCHAR(20) NOT NULL DEFAULT 'active',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    last_activity_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uk_cs_sessions_no (session_no),
    KEY idx_cs_sessions_user_activity (user_id, last_activity_at),
    KEY idx_cs_sessions_status (status_code),
    CONSTRAINT fk_cs_sessions_user FOREIGN KEY (user_id) REFERENCES users (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='客服会话';

CREATE TABLE IF NOT EXISTS cs_flow_states (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    session_id BIGINT UNSIGNED NOT NULL,
    flow_code VARCHAR(50) NOT NULL,
    status_code VARCHAR(20) NOT NULL,
    step_code VARCHAR(30) NOT NULL,
    slots JSON NOT NULL,
    stack_order INT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    KEY idx_cs_flow_states_session_status (session_id, status_code),
    CONSTRAINT fk_cs_flow_states_session FOREIGN KEY (session_id) REFERENCES cs_sessions (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='客服流程状态';

CREATE TABLE IF NOT EXISTS cs_messages (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    session_id BIGINT UNSIGNED NOT NULL,
    flow_state_id BIGINT UNSIGNED NULL,
    role VARCHAR(20) NOT NULL,
    message_type VARCHAR(20) NOT NULL,
    content TEXT NULL,
    payload JSON NULL,
    intent_code VARCHAR(50) NULL,
    confidence DECIMAL(5,4) NULL,
    flow_code VARCHAR(50) NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    KEY idx_cs_messages_session_time (session_id, created_at, id),
    KEY idx_cs_messages_flow_state (flow_state_id),
    CONSTRAINT fk_cs_messages_session FOREIGN KEY (session_id) REFERENCES cs_sessions (id),
    CONSTRAINT fk_cs_messages_flow_state FOREIGN KEY (flow_state_id) REFERENCES cs_flow_states (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='客服会话消息';

CREATE TABLE IF NOT EXISTS cs_work_orders (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    work_order_no VARCHAR(40) NOT NULL,
    user_id BIGINT UNSIGNED NOT NULL,
    order_no VARCHAR(40) NULL,
    work_order_type VARCHAR(20) NOT NULL,
    description TEXT NOT NULL,
    status_code VARCHAR(20) NOT NULL DEFAULT 'submitted',
    expected_at DATETIME NOT NULL,
    idempotency_key VARCHAR(64) NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uk_cs_work_orders_no (work_order_no),
    UNIQUE KEY uk_cs_work_orders_idem (idempotency_key),
    KEY idx_cs_work_orders_user_time (user_id, created_at),
    KEY idx_cs_work_orders_status (status_code),
    CONSTRAINT fk_cs_work_orders_user FOREIGN KEY (user_id) REFERENCES users (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='客服工单';

CREATE TABLE IF NOT EXISTS cs_refund_actions (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    session_id BIGINT UNSIGNED NOT NULL,
    user_id BIGINT UNSIGNED NOT NULL,
    order_id BIGINT UNSIGNED NOT NULL,
    order_item_id BIGINT UNSIGNED NOT NULL,
    refund_request_id BIGINT UNSIGNED NULL,
    refund_request_no VARCHAR(40) NULL,
    refund_type VARCHAR(20) NOT NULL,
    reason TEXT NOT NULL,
    requested_amount DECIMAL(12,2) NOT NULL,
    status_code VARCHAR(20) NOT NULL,
    idempotency_key VARCHAR(64) NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uk_cs_refund_actions_idem (idempotency_key),
    KEY idx_cs_refund_actions_session (session_id),
    KEY idx_cs_refund_actions_user (user_id),
    CONSTRAINT fk_cs_refund_actions_session FOREIGN KEY (session_id) REFERENCES cs_sessions (id),
    CONSTRAINT fk_cs_refund_actions_user FOREIGN KEY (user_id) REFERENCES users (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='客服退款追溯';

CREATE TABLE IF NOT EXISTS cs_faq_entries (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    category VARCHAR(50) NOT NULL,
    question VARCHAR(500) NOT NULL,
    answer TEXT NOT NULL,
    keywords VARCHAR(500) NULL,
    status_code VARCHAR(20) NOT NULL DEFAULT 'active',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    KEY idx_cs_faq_entries_category (category),
    KEY idx_cs_faq_entries_status (status_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='客服FAQ';

CREATE TABLE IF NOT EXISTS cs_knowledge_chunks (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    document_title VARCHAR(200) NOT NULL,
    category VARCHAR(50) NOT NULL,
    content TEXT NOT NULL,
    keywords VARCHAR(500) NULL,
    status_code VARCHAR(20) NOT NULL DEFAULT 'active',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    KEY idx_cs_knowledge_chunks_category (category),
    KEY idx_cs_knowledge_chunks_status (status_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='客服知识库分块';

CREATE TABLE IF NOT EXISTS cs_area_refs (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    area_id BIGINT UNSIGNED NOT NULL,
    parent_area_id BIGINT UNSIGNED NULL,
    area_name VARCHAR(100) NOT NULL,
    area_full_name VARCHAR(255) NULL,
    level INT NOT NULL,
    aliases VARCHAR(500) NULL,
    status_code VARCHAR(20) NOT NULL DEFAULT 'active',
    UNIQUE KEY uk_cs_area_refs_area (area_id),
    KEY idx_cs_area_refs_name (area_name),
    KEY idx_cs_area_refs_level (level),
    KEY idx_cs_area_refs_parent (parent_area_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='客服城市参考';

CREATE TABLE IF NOT EXISTS cs_traces (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    trace_id VARCHAR(64) NOT NULL,
    session_id BIGINT UNSIGNED NULL,
    message_id BIGINT UNSIGNED NULL,
    flow_state_id BIGINT UNSIGNED NULL,
    step VARCHAR(50) NOT NULL,
    intent_code VARCHAR(50) NULL,
    flow_code VARCHAR(50) NULL,
    action VARCHAR(100) NULL,
    tool_name VARCHAR(100) NULL,
    request_summary JSON NULL,
    response_summary JSON NULL,
    model_name VARCHAR(100) NULL,
    model_code VARCHAR(64) NULL,
    memory_refs JSON NULL,
    rag_refs JSON NULL,
    prompt_version VARCHAR(50) NULL,
    prompt_tokens INT NULL,
    completion_tokens INT NULL,
    latency_ms INT NULL,
    status_code VARCHAR(20) NOT NULL,
    error_code VARCHAR(60) NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    KEY idx_cs_traces_trace (trace_id),
    KEY idx_cs_traces_session_time (session_id, created_at),
    KEY idx_cs_traces_step_time (step, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='客服对话轨迹';
