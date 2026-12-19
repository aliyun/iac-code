# 阿里云流数据处理平台 DataHub

DataHub 是阿里云的流式数据（Streaming Data）处理平台，提供发布（Publish）、订阅（Subscribe）与分发能力，常用于持续采集应用事件、日志等数据供实时计算或下游存储、分析（[产品概述](https://help.aliyun.com/zh/datahub/product-overview/what-is-datahub)、[产品文档首页](https://help.aliyun.com/zh/datahub/)）。本页是 ROS 模板设计与离线校验 DataHub 资源的入口，覆盖 `ALIYUN::DATAHUB::Project` 与 `ALIYUN::DATAHUB::Topic`，不表示产品仅有这两类资源；离线判断不表示库存、权限、部署或运行时健康已验证。

## 资源模型与核心选型

- `ALIYUN::DATAHUB::Project`：项目，主题的顶层容器，可独立创建；部署地域须在官方支持范围内，以[项目资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)的地域说明为准。
- `ALIYUN::DATAHUB::Topic`：主题，数据的发布（Publish）与订阅（Subscribe）单元，接入数据与计算回写结果均可承接，数据按 `Lifecycle` 留存供下游消费；必须归属某个项目，由 `Properties.ProjectName` 指定，且只能在官方支持的地域创建（[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。由栈新建/配置主题时选用该创建类类型，只读查询类资源不会创建主题；地域清单、创建与只读查询的返回属性区分见[创建与复用专题](knowledge://clouds/aliyun/products/datahub/create-project-topic.md)。

**先定当前决策，再按需取专题**（有链接不等于都要读，不必列目录或搜索产品页）：只声明 Project/Topic（含参数绑定与输出引用）读「创建与复用」「记录类型」；要求实时计算、分发落地或判断端到端覆盖时才读「交付拆分」；结果需被持续订阅或进入下一级处理时才读「结果主题」；Project 创建失败或取值疑似不合规时才读「排查」。“流水线”“接入”等业务措辞不扩大资源范围，范围以实际要求声明的资源为准。

设计时先做三个选择：

1. **项目从哪来**：复用已有项目时无需声明 Project 资源，“必须同模板创建 Project”不是产品限制；同栈创建时用属性引用建立创建顺序。依赖写法、传参与必填表达、输出引用见[创建与复用专题](knowledge://clouds/aliyun/products/datahub/create-project-topic.md)。
2. **主题存什么数据**：结构化数据选 `TUPLE`，非结构化数据选 `BLOB`，该选择决定 `RecordSchema` 的有无。选型判断、`RecordSchema` 配套条件、`RecordType` 传参与取值限制及 `Lifecycle`/`ShardCount` 按需启用见[记录类型专题](knowledge://clouds/aliyun/products/datahub/select-record-type.md)。
3. **交付到哪一环**：需持续流式发布订阅与按生命周期存储时选 Topic；只建 Project/Topic 提供的是发布订阅通道，生产端写入、消费计算与分发到 MaxCompute、OSS 等（产品级能力，见[产品概述](https://help.aliyun.com/zh/datahub/product-overview/what-is-datahub)）都不在主题属性内配置，创建主题不等于已配置计算或分发；三环拆分与核实见[交付拆分专题](knowledge://clouds/aliyun/products/datahub/plan-stream-delivery.md)。加工结果还需被持续订阅或进入下一级处理时，把承接结果的主题一并纳入模板范围，由计算作业或自定义应用写入；只需归档分析时沿用分发路径，条件与边界见[结果主题专题](knowledge://clouds/aliyun/products/datahub/plan-result-topic.md)。

## 会改变设计的关键约束

以下取自官方资源定义与 `GetResourceType` 摘要（[Project](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)、[Topic](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）：

- 必填属性：Project 为 `ProjectName`、`Comment`；Topic 为 `ProjectName`、`TopicName`、`RecordType`、`Comment`，不得省略。两类资源的必填输入集合不同，不得把一个资源的输入、描述约束或命名规则套到另一个资源；逐项绑定与下游引用核对见创建与复用专题，`RecordSchema` 随 `RecordType` 变化的配套条件见记录类型专题。
- 命名：Project 的 `ProjectName` 长度 3–32 个字符，以小写英文字母开头；`TopicName` 长度 3–64 个字符，官方正文只写“以英文字母开头”，未限定小写。两者均可含数字、英文字母（区分大小写）和下划线 `_`；不得把 Project 的小写口径套到 `TopicName`，也不得反向放宽 Project。Topic 的 `ProjectName` 须与目标项目名一致并满足项目命名约束，长度同为 3–32 个字符，不得套用 `TopicName` 的 3–64 上限。约束作用于属性最终取值，经参数引用传入同样生效。
- 描述：`Comment` 均为必填，计数口径按资源区分：Project 为 3~1024 个**字节**（有下限也有上限），Topic 为 3~1024 个**字符**（Topic 官方定义正文，链接见本节首）。两者单位不同，不得互相套用；参数层按字符数的 `MinLength`/`MaxLength` 不能替代字节核算，判定方法与反例见排查专题。
- 不可更新：官方属性表中 Project 的 `ProjectName`、`Comment` 与 Topic 全部属性（含 `RecordType`、`RecordSchema`、`ShardCount`、`Lifecycle`）“允许更新”均为否：按一次定值设计，变更需评估新建资源等替代方案，不依赖栈更新。具体替换与数据迁移行为未被现有资料覆盖，不推断。
- `RecordType` 取值仅 `TUPLE`（结构化）/`BLOB`（非结构化），此为 schema `AllowedValues` 的完整枚举；业务把取值收敛到子集时的分层表达见记录类型专题。
- `Fn::GetAtt` 可用输出：Project 为 `ProjectName`；Topic 为 `ProjectName`、`TopicName`，不得推广到其他 DataHub 资源类型。`Ref` 对这两类资源的返回值未被现有证据覆盖，需要时查 schema，不得猜测。

Project 创建失败或取值疑似不合规时按[排查专题](knowledge://clouds/aliyun/products/datahub/troubleshoot-project-creation.md)核对描述字节区间、命名、属性绑定与输出引用。

## 查询入口与导航

1. 生成模板前先读共享 Wiki [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)（ROS 原生模板实践与常用函数）。[template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)（AssociationProperty、Label、分组）只在交付要求指定参数或输出元数据时读；未指定关联属性元数据时按创建与复用专题直接省略该字段，不必读该页或联网查表。产品归属不明时查[产品导航 index.md](knowledge://clouds/aliyun/products/index.md)。
2. 入口与专题已附官方链接的约束直接采用，不为同一字段重复联网核对，也不对已双源核对的字段做保险性重抓；仅对未覆盖、存疑或有版本差异的字段查询：`aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<完整资源类型>"})` 查官方 schema，文档检索用 `aliyun_doc_search`（ROS 传 `category_id=28850`）。摘要被截断或只给出部分约束（如只有长度上限、只写“字母开头”）时查官方资源定义正文补全，不把摘录当完整枚举、校验白名单或完整约束；不得凭字段名或 API/SDK 参数推断 ROS 层级与必填性，也不得用未经核实的记忆值替代官方约束。无法确认时如实标注未核实项。
3. 元数据查询、文档检索或抓取的瞬时失败（服务暂不可用、名称解析失败等）不代表 API 不受支持、资源类型不存在或已引用约束有误：短暂等待后原样重试同一调用一次，不在同一轮并行改用其他联网工具，也不逐个工具轮试；仍失败即停止联网，退回本页与专题已核实约束继续编写并标注未核实项，不把网络失败写成产品结论。
