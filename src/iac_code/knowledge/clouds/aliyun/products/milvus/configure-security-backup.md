# 配置实例参数、加密与备份

本页覆盖创建 Milvus 实例时补充实例级配置、安全、备份和管理属性的操作判断。字段级完整定义以[官方 ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-milvus-instance)为准。

## 何时采用

- 需要实例级参数覆盖时设置 `Configuration`；它是 YAML 格式字符串，不是 ROS map 或 list。需要启用 AI 功能时评估 `AiFunction`。
- 需要 OSS 数据加密时评估 `Encrypted`，并按需提供 `KmsKeyId`；是否必须同时提供、是否可使用默认密钥以官方资源定义为准。
- 需要自动备份时评估 `AutoBackup`；需要填写备份恢复信息时使用 `BackupRestoreInfo`（map）。
- 需要按资源组隔离或打标签管理时设置 `ResourceGroupId` 与 `Tags`，用于分账、授权或分组管理。

## 依赖什么

- `KmsKeyId` 指向 KMS 管理的密钥；启用加密前确认密钥存在且调用方具备使用权限。资源本身只接收密钥 ID，不负责创建密钥。
- `BackupRestoreInfo` 的内部字段未在官方摘要中给出；恢复或指定备份前先确认字段结构与备份可用性，不凭字段名拼对象。
- `ResourceGroupId` 指向已有资源组；资源组创建与管理不在本资源范围内。
- `Tags` 最多 20 项。官方摘录给出常见示例字段 `Key` 与 `Val`，但描述被截断；完整字段结构以官方资源定义为准，不据此建立校验白名单。

## 容易踩的坑

- `Configuration` 必须保持字符串化 YAML：把 YAML 对象展开成 ROS map，或把业务配置键当作 ROS 属性，都会破坏字段层级。
- `Encrypted` 与 `KmsKeyId` 的条件必填关系未在摘要中给出；只写 `Encrypted` 而未确认密钥条件，可能导致部署失败或达不到预期加密形态。
- 自动备份不等于可任意恢复；恢复前置条件、备份可用性与 `BackupRestoreInfo` 结构须查官方资源定义。
- `AiFunction` 的可用性与目标版本支持范围以产品文档为准，不要把产品能力描述直接推断为属性默认值。
- 这些均为可选属性：只在明确需要时写入，不主动补齐默认值。

## 官方来源

- 可选属性、类型与数量约束：https://help.aliyun.com/zh/ros/developer-reference/aliyun-milvus-instance
- 产品能力、配置与运维背景：https://help.aliyun.com/zh/milvus/
