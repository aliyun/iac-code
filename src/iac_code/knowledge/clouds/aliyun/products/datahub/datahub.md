# 阿里云流数据处理平台 DataHub

DataHub 是阿里云的流式数据（Streaming Data）处理平台，提供流式数据的发布（Publish）、订阅（Subscribe）与分发能力，用于构建基于流式数据的实时分析与应用。其资源层级为 Project（项目）与 Topic（主题）：Project 是顶层容器，Topic 是项目下的数据主题。ROS 原生模板使用 `ALIYUN::DATAHUB::Project` 与 `ALIYUN::DATAHUB::Topic` 组织这两层资源（[产品概述](https://help.aliyun.com/zh/datahub/product-overview/what-is-datahub)、[DataHub 产品文档](https://help.aliyun.com/zh/datahub/)）。

## 资源与核心选型

- `ALIYUN::DATAHUB::Project`：顶层容器，用于创建数据总线项目，可独立创建；`ProjectName` 与 `Comment` 均必填且官方标记为不可更新，应在首次创建前确定。地域判断、命名与描述约束、可用输出，以及复用已有项目还是同栈创建的取舍见[创建与复用 DataHub 项目和主题](knowledge://clouds/aliyun/products/datahub/datahub-create-project-and-topic.md)（[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)）。
- `ALIYUN::DATAHUB::Topic`：用于在项目下创建主题的创建型资源，需要由栈新建或配置主题时用它，不是既有主题的只读查询入口；必须归属某个 Project，`Properties.ProjectName` 须与目标项目的 `ProjectName` 完全一致；必填属性为 `ProjectName`、`TopicName`、`Comment`、`RecordType`（`RecordSchema` 的条件必填见[主题记录类型与存储配置](knowledge://clouds/aliyun/products/datahub/datahub-topic-record-settings.md)）；复用已有项目与同栈创建都合法，“必须同模板创建 Project”不是产品限制（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。两种做法的依赖写法与取舍见[创建与复用 DataHub 项目和主题](knowledge://clouds/aliyun/products/datahub/datahub-create-project-and-topic.md)；把既有主题迁入模板、把主题名参数化或保护既有主题时的最终值校验、大小写比对与不可更新判断见[迁移与参数化 DataHub 主题名](knowledge://clouds/aliyun/products/datahub/datahub-topic-name-migration.md)。
- 主题数据形态：`RecordType` 取 `TUPLE`（结构化）或 `BLOB`（非结构化），按业务数据形态选择；`RecordSchema` 配对、生命周期与初始分片数见[主题记录类型与存储配置](knowledge://clouds/aliyun/products/datahub/datahub-topic-record-settings.md)（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。
- 参数绑定与改绑、条件复用、字段取舍、`Ref`/`Fn::GetAtt`、输出与字段查证顺序见[DataHub 模板引用与参数约束](knowledge://clouds/aliyun/products/datahub/datahub-template-checks.md)。

## 关键约束

- 类型名：产品段全大写，写作 `ALIYUN::DATAHUB::Project`、`ALIYUN::DATAHUB::Topic`，与官方资源文档标题一致；文档 URL 中的小写 `datahub` 只是路径写法，不构成另一种类型写法。本页与专题的类型名、必填与可选属性清单、命名数值与输出清单均已按官方资源正文核实，可直接引用；未覆盖字段或正文冲突以官方资源正文为准，schema 摘要只作辅助。字段查证口径见[DataHub 模板引用与参数约束](knowledge://clouds/aliyun/products/datahub/datahub-template-checks.md)。
- 命名按字段分别适用：`TopicName` 以英文字母开头（首字母可大写）、英文字母区分大小写，`ProjectName` 的小写首字母规则不适用于主题名，迁移比对与参数校验不得做大小写归一化；长度、允许字符、最终值判定与复核样例见[迁移与参数化 DataHub 主题名](knowledge://clouds/aliyun/products/datahub/datahub-topic-name-migration.md)，项目名口径见[创建与复用 DataHub 项目和主题](knowledge://clouds/aliyun/products/datahub/datahub-create-project-and-topic.md)。
- 描述：Project 与 Topic 的 `Comment` 都必填、不可更新，但 Project 按字节计长、Topic 按字符计长，不得互相套用；判定口径见[创建与复用 DataHub 项目和主题](knowledge://clouds/aliyun/products/datahub/datahub-create-project-and-topic.md)。
- 输出：已核实的 `Fn::GetAtt` 输出为 Project 的 `ProjectName`，以及 Topic 的 `ProjectName`、`TopicName`。输出读取资源实际返回属性，不用输入参数替代；引用细节见[DataHub 模板引用与参数约束](knowledge://clouds/aliyun/products/datahub/datahub-template-checks.md)（[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)、[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。

## 按需查阅

按当前要判断的事情选读专题，不必逐页通读；每页都回链本入口。

- 改资源类型、参数绑定、`Ref`/`Fn::GetAtt`、条件与输出，或确认字段查证顺序 → [DataHub 模板引用与参数约束](knowledge://clouds/aliyun/products/datahub/datahub-template-checks.md)。
- 迁入既有主题、保护既有主题、把主题名参数化或比对主题名称 → [迁移与参数化 DataHub 主题名](knowledge://clouds/aliyun/products/datahub/datahub-topic-name-migration.md)。
- 复用已有项目还是同栈创建、项目命名/描述与地域 → [创建与复用 DataHub 项目和主题](knowledge://clouds/aliyun/products/datahub/datahub-create-project-and-topic.md)。
- 记录类型、`RecordSchema`、生命周期与分片，或迁移时核对既有存储配置、评估容量调整 → [主题记录类型与存储配置](knowledge://clouds/aliyun/products/datahub/datahub-topic-record-settings.md)。
- 通用 ROS 结构、函数与输出语法在写法不确定时再查 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)，参数字段语义同理查 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)；产品归属或跨产品导航见[产品导航 index.md](knowledge://clouds/aliyun/products/index.md)。
