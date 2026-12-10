# 核对 IMM 字段与官方 schema

返回主入口：[智能媒体管理（IMM）](knowledge://clouds/aliyun/products/imm/imm.md)。

本专题说明 IMM 字段、命名规则或输出属性存疑时应核对哪些官方来源，以及哪些证据不能扩展成完整约束。已核对约束的速查见[主入口](knowledge://clouds/aliyun/products/imm/imm.md)。

## 何时核对

- 主入口与专题未覆盖的字段、命名细则或版本差异。
- 离线摘要中标注截断的内容需要精确值：`ProjectName` 完整命名规则、`ALIYUN::IMM::Project` 的 `ServiceRole` 默认角色名、`ALIYUN::IMM::Project2` 的 `ServiceRole` 完整说明、`DatasetMaxEntityCount` 与 `DatasetMaxRelationCount` 的预留配置说明、`DatasetMaxTotalFileSize` 默认值。
- 官方摘要注明除示例使用的属性外，其他部署模式可能有条件必选项，需按对应资源定义核对。
- 不同来源对同一属性的说法冲突，需要以官方 schema 仲裁。

## 核对入口

- 优先读取目标资源的官方 schema：`ALIYUN::IMM::Project` 见 <https://help.aliyun.com/zh/ros/developer-reference/aliyun-imm-project#concept-4d9fab8>，`ALIYUN::IMM::Project2` 见 <https://help.aliyun.com/zh/ros/developer-reference/aliyun-imm-project2>。
- 需要结构化元数据时，使用 ROS `GetResourceType` 查询；`ResourceType` 必须逐字填写目标类型。`ALIYUN::IMM::Project` 与 `ALIYUN::IMM::Project2` 是不同类型，不可互相替代。
- 核对属性名、必填性、`Range` / `Length` 约束与输出属性时，以目标资源自己的 schema 为准；不要用另一类型、OpenAPI 或 SDK 参数名代替。

## 证据边界

- 摘录只给出部分取值或说明时，不能当作完整枚举或校验白名单；Range / Length 约束可据此核对取值，但完整语义仍以官方资源文档为准。
- 被截断的默认角色名、命名规则与预留配置说明不要凭记忆补写，需要精确值时查询官方 schema。
- IMM OpenAPI / SDK 的参数名（如 `CreateProject` 的 `ProjectName`）不能直接映射为 ROS 属性名、必填性或层级。
- 官方证据不可得时保留“未确认”状态，不要把资料不可得当作字段或资源不受支持的证据，也不要用试错部署替代 schema 核对。

## 官方来源

- `ALIYUN::IMM::Project` 资源 schema：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-imm-project#concept-4d9fab8>
- `ALIYUN::IMM::Project2` 资源 schema：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-imm-project2>
