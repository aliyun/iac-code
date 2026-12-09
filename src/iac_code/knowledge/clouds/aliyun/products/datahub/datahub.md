# 阿里云流数据处理平台 DataHub

DataHub 是阿里云的流式数据（Streaming Data）处理平台，提供流式数据的发布（Publish）、订阅（Subscribe）与分发能力，用于构建基于流式数据的实时分析与应用（[产品概述](https://help.aliyun.com/zh/datahub/product-overview/what-is-datahub)、[DataHub 产品文档](https://help.aliyun.com/zh/datahub/)）。ROS 原生模板用 `ALIYUN::DATAHUB::Project`（项目）与 `ALIYUN::DATAHUB::Topic`（主题）组织流式数据。

## 资源与核心选型

- `ALIYUN::DATAHUB::Project`：顶层容器，可独立创建。命名与描述约束、可用输出，以及复用已有项目还是同栈创建的取舍见[创建与复用 DataHub 项目和主题](knowledge://clouds/aliyun/products/datahub/datahub-create-project-and-topic.md)（[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)）。
- `ALIYUN::DATAHUB::Topic`：项目下的数据主题，必须归属某个 Project，`Properties.ProjectName` 须与目标项目的 `ProjectName` 完全一致；复用已有项目与同栈创建都合法，“必须同模板创建 Project”不是产品限制（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。两种做法的依赖写法与取舍见[创建与复用 DataHub 项目和主题](knowledge://clouds/aliyun/products/datahub/datahub-create-project-and-topic.md)。
- 主题的数据形态：`RecordType` 取 `TUPLE`（结构化）或 `BLOB`（非结构化），按业务数据形态选择；与 `RecordSchema` 的配对约束、生命周期与初始分片数的按需启用见[主题记录类型与存储配置](knowledge://clouds/aliyun/products/datahub/datahub-topic-record-settings.md)（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。引用写法与参数约束对齐见[DataHub 模板引用与离线校验](knowledge://clouds/aliyun/products/datahub/datahub-template-checks.md)。

## 关键约束

- 命名：`ProjectName` 与 `TopicName` 均必填，以字母开头，仅允许字母、数字、下划线 `_`；项目名与主题名的长度限值不同，不可互相套用（[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)、[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。
- 描述：`Comment` 在两类资源中都必填，长度约束按资源区分，Project 的上限不可套用到 Topic（[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)、[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。
- 具体限值、条件必填项与易错边界见对应专题；未覆盖字段按下方顺序查证。

## 查询顺序与失败处理

1. 编写模板前先读共享 Wiki [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)（ROS 原生模板最佳实践与常用函数）；参数规范（AssociationProperty、Label、分组）见 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)；产品归属不明时查[产品导航 index.md](knowledge://clouds/aliyun/products/index.md)。
2. 字段问题先读上面对应专题（离线且已核实）：命名与描述、`RecordType`/`RecordSchema` 配对、`Lifecycle`/`ShardCount` 与可用输出均已覆盖，通常无需再查 API 元数据。专题未覆盖、存疑或有版本差异时再按官方资料核实：用 `aliyun_doc_search`（ROS 传 `category_id=28850`）检索产品与资源文档，摘要不够时用 `web_fetch` 读取专题所附官方资源文档页全文；环境提供 `aliyun_api` 时按 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md) 调 `GetResourceType` 查资源 schema，只有 `aliyun_api_doc` 可用时用 `aliyun_api_doc(product="ros", action="GetResourceType", detail="full")` 查该 API 的官方元数据，资源级属性仍以官方资源文档页为准。不得凭字段名或 API/SDK 参数推断 ROS 层级，也不得猜测取值；无法确认时如实说明。
3. API 元数据暂时不可用、DNS 解析失败等瞬时错误：短暂等待后原样重试同一调用一次，不改 product、action 与参数；仍失败则报告为瞬时失败，退回已核实约束与任务明确给定的取值继续编写并标注未核实项。不得据此判定该 API 不受支持或资源类型不存在，也不得以未经核实的记忆值替代官方约束。
