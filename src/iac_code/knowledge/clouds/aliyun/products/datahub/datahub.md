# 阿里云流数据处理平台 DataHub

DataHub 提供流式数据发布、订阅与分发。Project 管理项目，Topic 承载项目下的数据流（[产品概述](https://help.aliyun.com/zh/datahub/product-overview/what-is-datahub)）。

## 核心选型

- `ALIYUN::DATAHUB::Project`：顶层项目容器，可独立创建。必填 `ProjectName`、`Comment`（均 String），官方标记不可更新，创建前定稿；官方未列已核实可选属性（[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)）。
- `ALIYUN::DATAHUB::Topic`：项目下的创建型主题资源，不是既有主题的只读查询入口。必须归属某个 Project，`Properties.ProjectName` 须与目标项目名完全一致。必填 `ProjectName`、`TopicName`、`Comment`、`RecordType`（均 String）；`RecordSchema`（String）在 `RecordType=TUPLE`（结构化）时必填、`BLOB`（非结构化）时不传；`Lifecycle`、`ShardCount` 为可选整数，未被要求不补写（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。
- 项目依赖：复用已有项目时 `ProjectName` 经 String 参数 `Ref` 或合规字面量传入，模板不声明 Project；同栈创建时用 `Fn::GetAtt` 引用 Project 的 `ProjectName`，引用即隐式依赖，无需 `DependsOn`。
- 已核实 `Fn::GetAtt` 输出：Project 为 `ProjectName`；Topic 为 `ProjectName`、`TopicName`。输出只用资源实际返回属性，不用参数或另一资源属性替代；`Ref` 的资源返回值官方未覆盖，需查官方定义。
- 参数落位：必填参数靠省略 `Default` 落实，`Required` 只是前端标记；调用方限定的取值用参数 `AllowedValues` 表达，不改成字面量硬编码；只写被要求的字段与元数据，不补可选属性。

## 配置迁移的常用判断

- `ShardCount` 是不可更新的初始分片数。吞吐增长时先查控制台或 API，按[保护既有 DataHub 主题配置](knowledge://clouds/aliyun/products/datahub/datahub-topic-config-protection.md)评估服务伸缩和模板变更的影响（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)、[产品概述](https://help.aliyun.com/zh/datahub/product-overview/what-is-datahub)）。
- **改绑与条件复用**：属性 `Ref` 改指调用方指定的参数，按新参数最终值重核约束与下游引用；“保留原参数”指保留参数声明而非保留原绑定，即使未被资源或输出引用也保留声明。启用时机按条件表达式的比较取值判断，不看条件名或草稿现状；资源与引用它的输出复用调用方指定的同一既有 `Condition`，不新建同义条件，也不删除未被要求删除的条件声明。

## 定稿路径与按需专题

仅调整类型、参数绑定、条件或输出时，按上文核对并保留调用方指定的参数、枚举和条件。需要校验实际取值、迁移资源或核实约束时，按场景查阅：

- 名称/描述字面值校验、复用与同栈取舍、可创建地域 → [创建与复用 DataHub 项目和主题](knowledge://clouds/aliyun/products/datahub/datahub-create-project-and-topic.md)。
- `TopicName` 规则、大小写比对、名称预校验 → [迁移与参数化 DataHub 主题名](knowledge://clouds/aliyun/products/datahub/datahub-topic-name-migration.md)。
- 既有主题接管/迁移、不可更新影响评审 → [保护既有 DataHub 主题配置](knowledge://clouds/aliyun/products/datahub/datahub-topic-config-protection.md)。
- `RecordSchema` 格式与切换、`Lifecycle`/`ShardCount` 取值与容量 → [主题记录类型与存储配置](knowledge://clouds/aliyun/products/datahub/datahub-topic-record-settings.md)。
- 参数元数据、`Required`/`Default` 语义、计长单位或只读查询/`Ref` 返回值有争议 → [DataHub 模板引用与参数约束](knowledge://clouds/aliyun/products/datahub/datahub-template-checks.md)。

约束以官方资源正文为准，运行现状查控制台或 API。通用语法见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md) 与 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)，跨产品选型见[产品导航 index.md](knowledge://clouds/aliyun/products/index.md)。
