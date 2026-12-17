# 阿里云流数据处理平台 DataHub

DataHub 是阿里云的流式数据（Streaming Data）处理平台，提供流式数据的发布（Publish）、订阅（Subscribe）与分发能力，用于构建基于流式数据的实时分析与应用。其资源层级为 Project（项目）与 Topic（主题）：Project 是顶层容器，Topic 是项目下的数据主题。ROS 原生模板使用 `ALIYUN::DATAHUB::Project` 与 `ALIYUN::DATAHUB::Topic` 组织这两层资源（[产品概述](https://help.aliyun.com/zh/datahub/product-overview/what-is-datahub)、[DataHub 产品文档](https://help.aliyun.com/zh/datahub/)）。

## 资源与核心选型

- `ALIYUN::DATAHUB::Project`：顶层容器，用于创建数据总线项目，可独立创建；`ProjectName` 与 `Comment` 均必填且官方标记为不可更新，应在首次创建前确定。地域判断、命名与描述约束、可用输出，以及复用已有项目还是同栈创建的取舍见[创建与复用 DataHub 项目和主题](knowledge://clouds/aliyun/products/datahub/datahub-create-project-and-topic.md)（[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)）。参数绑定与资源输出引用口径见[DataHub 模板引用与参数约束](knowledge://clouds/aliyun/products/datahub/datahub-template-checks.md)。
- `ALIYUN::DATAHUB::Topic`：项目下的数据主题，必须归属某个 Project，`Properties.ProjectName` 须与目标项目的 `ProjectName` 完全一致；复用已有项目与同栈创建都合法，“必须同模板创建 Project”不是产品限制（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。两种做法的依赖写法与取舍见[创建与复用 DataHub 项目和主题](knowledge://clouds/aliyun/products/datahub/datahub-create-project-and-topic.md)。
- 主题数据形态：`RecordType` 取 `TUPLE`（结构化）或 `BLOB`（非结构化），按业务数据形态选择；`RecordSchema` 配对、生命周期与初始分片数见[主题记录类型与存储配置](knowledge://clouds/aliyun/products/datahub/datahub-topic-record-settings.md)（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。
- ROS 模板的通用结构、`Ref`/`Fn::GetAtt`、条件与输出规则见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)，参数字段语义见 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)，产品归属或跨产品导航见[产品导航 index.md](knowledge://clouds/aliyun/products/index.md)；DataHub 专属的参数与输出边界见[DataHub 模板引用与参数约束](knowledge://clouds/aliyun/products/datahub/datahub-template-checks.md)。

## 关键约束

- Project 命名：`ProjectName` 必填且不可更新，长度为 3～32 个字符，以小写英文字母开头，可包含数字、英文字母（区分大小写）和下划线 `_`（[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)）。
- Project 描述：`Comment` 必填且不可更新，最终取值长度须为 3～1024 个字节；字面量与参数引用都按解析后的最终字节数核对。边界判定与参数传入时的易错口径见[创建与复用 DataHub 项目和主题](knowledge://clouds/aliyun/products/datahub/datahub-create-project-and-topic.md)和[DataHub 模板引用与参数约束](knowledge://clouds/aliyun/products/datahub/datahub-template-checks.md)。
- Topic 命名与描述：`TopicName` 必填，长度为 3～64 个字符，以英文字母开头，仅允许英文字母、数字、下划线 `_`；`Comment` 必填，但给定官方摘录未列出长度约束，未列出不等于无约束，使用前按 Topic 资源文档当前正文核对，不得套用 Project 的字节口径（[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。
- 输出：已核实的 `Fn::GetAtt` 输出为 Project 的 `ProjectName`，以及 Topic 的 `ProjectName`、`TopicName`。输出读取资源实际返回属性，不用输入参数替代；引用细节见[DataHub 模板引用与参数约束](knowledge://clouds/aliyun/products/datahub/datahub-template-checks.md)（[Project 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)、[Topic 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。
- 证据口径：官方资源正文与资源 schema 摘要冲突时，以正文为准；摘要只给出 `Comment` 上限 1024 时不能推断没有最小长度。未覆盖字段按官方资源文档核对，不凭字段名或摘要缺失推断约束不存在。
