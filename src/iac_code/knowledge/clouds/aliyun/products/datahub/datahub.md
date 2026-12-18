# 阿里云流数据处理平台 DataHub

DataHub 是阿里云的流式数据（Streaming Data）处理平台，提供流式数据的发布（Publish）、订阅（Subscribe）与分发能力，用于构建实时分析与应用。资源分两层：Project 是顶层项目容器，Topic 是项目下的数据主题，ROS 原生类型为 `ALIYUN::DATAHUB::Project` 与 `ALIYUN::DATAHUB::Topic`（[产品概述](https://help.aliyun.com/zh/datahub/product-overview/what-is-datahub)）。

## 核心选型

- `ALIYUN::DATAHUB::Project`：顶层项目容器，可独立创建。必填 `ProjectName`、`Comment`（均 String），官方标记不可更新，创建前定稿；官方未列已核实可选属性（[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)）。
- `ALIYUN::DATAHUB::Topic`：项目下的创建型主题资源，不是既有主题的只读查询入口。必须归属某个 Project，`Properties.ProjectName` 须与目标项目名完全一致。必填 `ProjectName`、`TopicName`、`Comment`、`RecordType`（均 String）；`RecordSchema`（String）在 `RecordType=TUPLE`（结构化）时必填、`BLOB`（非结构化）时不传；`Lifecycle`、`ShardCount` 为可选整数，未被要求不补写（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。
- 项目依赖：复用已有项目时 `ProjectName` 经 String 参数 `Ref` 或合规字面量传入，模板不声明 Project；同栈创建时用 `Fn::GetAtt` 引用 Project 的 `ProjectName`，引用即隐式依赖，无需 `DependsOn`。
- 已核实 `Fn::GetAtt` 输出：Project 为 `ProjectName`；Topic 为 `ProjectName`、`TopicName`。输出只用资源实际返回属性，不用参数或另一资源属性替代；`Ref` 的资源返回值官方未覆盖，需查官方定义。
- 参数落位：必填参数靠省略 `Default` 落实，`Required` 只是前端标记；调用方限定的取值用参数 `AllowedValues` 表达，不改成字面量硬编码；只写被要求的字段与元数据，不补可选属性。

## 配置迁移的常用判断

- **初始分片数不是扩缩入口**：`ShardCount` 含义为初始 Shard 数目，官方标记不允许更新；产品概述的吞吐动态伸缩是服务能力，不能证明该模板属性可经栈更新原位扩缩。既有主题吞吐增长时先经控制台/API 核对现状，再按不可更新配置评审；改模板初始分片数不是既有主题扩缩路径，也不承诺替换/重建或云端扩缩结果。证据区分、核对顺序与影响评审见[保护既有 DataHub 主题配置](knowledge://clouds/aliyun/products/datahub/datahub-topic-config-protection.md)（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)、[产品概述](https://help.aliyun.com/zh/datahub/product-overview/what-is-datahub)）。
- **改绑与条件复用**：属性 `Ref` 改指调用方指定的参数，按新参数最终值重核约束与下游引用；“保留原参数”指保留参数声明而非保留原绑定，即使未被资源或输出引用也保留声明。启用时机按条件表达式的比较取值判断，不看条件名或草稿现状；资源与引用它的输出复用调用方指定的同一既有 `Condition`，不新建同义条件，也不删除未被要求删除的条件声明。

## 定稿路径与按需专题

本页类型名、必填项、不可更新标记与已核实输出均对照官方资源正文核实过。调用方已给定字段集、绑定、取值与输出，或只改类型/绑定/条件/输出而不改名称、存储与项目依赖最终值时，本页足以定稿（含把未定类型解析为上述官方类型），不必再查 schema 摘要或展开专题复核；按调用方约定声明参数并绑定 `Ref` 属常规定稿，不是改绑或迁移，草稿已有的参数声明、`AllowedValues`、条件与输出按调用方要求保留。参数命名、类型、元数据与引用写法等通用约定以本次请求为准，本库只记录产品约束、不定义通用命名规则，不必为确认这些约定检索其他产品页或 ROS 通用页。仅当字面量取值需校验、既有主题迁移/保护、约束冲突或运行现状待确认时，才按需读：

- 名称/描述字面值校验、复用与同栈取舍、可创建地域 → [创建与复用 DataHub 项目和主题](knowledge://clouds/aliyun/products/datahub/datahub-create-project-and-topic.md)。
- `TopicName` 规则、大小写比对、名称预校验 → [迁移与参数化 DataHub 主题名](knowledge://clouds/aliyun/products/datahub/datahub-topic-name-migration.md)。
- 既有主题接管/迁移、不可更新影响评审 → [保护既有 DataHub 主题配置](knowledge://clouds/aliyun/products/datahub/datahub-topic-config-protection.md)。
- `RecordSchema` 格式与切换、`Lifecycle`/`ShardCount` 取值与容量 → [主题记录类型与存储配置](knowledge://clouds/aliyun/products/datahub/datahub-topic-record-settings.md)。
- 参数元数据、`Required`/`Default` 语义、计长单位或只读查询/`Ref` 返回值有争议 → [DataHub 模板引用与参数约束](knowledge://clouds/aliyun/products/datahub/datahub-template-checks.md)。

未覆盖、冲突或需确认运行现状时查官方资源正文、DataHub 控制台或 API，schema 摘要只作辅助。通用 ROS 语法在本页与专题都未覆盖时才查 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)（以 ECS 示例为主）与 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)；跨产品导航见[产品导航 index.md](knowledge://clouds/aliyun/products/index.md)。
