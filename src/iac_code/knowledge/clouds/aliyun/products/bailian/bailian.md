# 百炼（Bailian）

百炼是阿里云的大模型服务平台，提供模型调用与知识库检索增强（RAG）能力。原生 ROS 模板（`ROSTemplateFormatVersion: 2015-09-01`）用两类资源管理这些能力：[`ALIYUN::Bailian::Index`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bailian-index) 在指定工作空间把数据中心里的文档、音视频或结构化数据建成可检索的知识库，解决“检索什么知识”；[`ALIYUN::Bailian::ApiKey`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bailian-apikey) 签发调用百炼服务的鉴权凭据，解决“用什么身份调用”。以下判断适用于这两类资源的模板编写、修改与离线核对。

## 核心选型

- 知识库形态 `StructureType`（必填，小写枚举）：`unstructured` 面向文档检索或音视频知识库，`structured` 面向数据查询或图片问答知识库。先按数据形态定型，再决定导入与检索配置。
- 数据来源 `SourceType`（必填，大写枚举）：`DATA_CENTER_FILE` 导入指定文件，`DATA_CENTER_CATEGORY` 按类目导入文件；两种方式各自条件必填对应的 ID 列表，导入前置与结构化导入见[创建知识库](knowledge://clouds/aliyun/products/bailian/create-knowledge-base.md)。
- 向量存储 `SinkType`：默认 `BUILT_IN` 由平台托管、无额外资源依赖；`ADB` 接自有 AnalyticDB for PostgreSQL 实例，实例须预先存在并条件必填实例信息，取舍见[创建知识库](knowledge://clouds/aliyun/products/bailian/create-knowledge-base.md)。
- 规格 `PipelineCommercialType`：默认 `standard`（标准版）；`enterprise`（企业版）须另配 RCU 数，见[创建知识库](knowledge://clouds/aliyun/products/bailian/create-knowledge-base.md)。
- 是否随栈签发密钥：需要由资源栈统一管理凭据生命周期时声明 `ApiKey`；复用已有密钥时不声明该资源，见[管理 API 密钥](knowledge://clouds/aliyun/products/bailian/manage-api-keys.md)。
- 分块、召回与重排都是可选调优能力，按需启用、不必补齐默认值，启用条件与联动约束见[调优分块与检索](knowledge://clouds/aliyun/products/bailian/tune-chunking-and-retrieval.md)。

## 关键约束与资源依赖

- `Index` 必填 `Name`、`SourceType`、`StructureType`、`WorkspaceId`；`Name` 1–20 字符，支持中文、英文、数字、下划线 `_`、连字符 `-`、句点 `.`、冒号 `:`；`Description` 可选，0–1000 字符。
- 枚举值大小写敏感：`StructureType` 为小写，`SourceType`、`SinkType` 为大写，按官方原值写入，不凭记忆扩展取值。
- 工作空间是前置资源：知识库只能创建在已有工作空间中，`WorkspaceId` 由调用方经参数（`Ref`）或已有值传入，不在模板内硬编码。离线目录未收录百炼工作空间资源类型；确需同栈创建时，先经官方 ROS 资源目录核实类型与属性，再用 `Ref` 引用其逻辑 ID 形成隐式依赖，不得虚构类型。数据中心文件/类目与 AnalyticDB 实例同样默认复用已有资源，对应 ID 由调用方传入。
- 两类资源无属性级相互引用，可在同一模板独立声明，也可分栈管理，默认无创建顺序要求；仅当业务确需 `Ref` 无法表达的先后顺序时用 `DependsOn` 显式声明，目标必须是已声明资源，不虚构依赖。
- 已核实输出：`Index` 仅 `Id`，`ApiKey` 仅 `ApiKeyId`、`Key`；`Fn::GetAtt` 只能取这些属性，不使用清单外的别名。`Key` 为凭据明文，是否在 `Outputs` 暴露见[管理 API 密钥](knowledge://clouds/aliyun/products/bailian/manage-api-keys.md)。

## 操作判断

- 条件创建：按参数决定是否创建资源时，在 `Conditions` 中定义条件（如 `{"Fn::Equals": [{"Ref": "<参数名>"}, "<取值>"]}`），资源与引用其输出的 `Outputs` 条目携带同一 `Condition`，避免输出引用未创建的资源。
- 需求以文字明确指定的模式、版本或规格必须落到对应 ROS 属性，即使等于服务默认值也显式写入；其余可选属性不主动补齐，条件必填项则必须随联动字段补齐。
- 未覆盖字段或标注“摘要截断/未展开”的约束：先查 ROS `GetResourceType`，不足再 `aliyun_doc_search`（ROS 类目 `category_id=28850`）或官方资源定义页核实，不得凭 API/SDK 参数名推断 ROS 嵌套、属性名或必填性。元数据服务或文档抓取临时失败（如 DNS 解析失败）可短暂等待后重试同一调用一次，仍失败则如实报告临时失败，不据此判定 API 或资源不受支持，也不凭记忆补全；可退回已核实字段完成模板。
- 模板写入后回读，确认 JSON 可解析（如 Python `json` 模块），逐项核对资源类型、属性键、枚举、条件必填与引用表达式；环境可用时执行 ROS `ValidateTemplate`（`TemplateURL` 支持本地文件路径）。离线校验通过不等于云端部署、库存、权限或运行时健康已验证。

## 导航

- [ROS 模板通用实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：模板结构、函数用法与通用交付规则。
- [参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：`AssociationProperty`、`Label` 与参数分组。
- [产品导航](knowledge://clouds/aliyun/products/index.md)：其他产品知识与专题。
