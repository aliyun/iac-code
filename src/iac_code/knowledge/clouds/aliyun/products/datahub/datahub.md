# 阿里云流数据处理平台 DataHub

DataHub 是阿里云的流式数据（Streaming Data）处理平台，提供流式数据的发布（Publish）、订阅与分发能力，适合把上游事件流接入实时分析与消费应用；是否适配某条既定链路，取决于上下游是否在官方对接与分发范围内（[产品概述](https://help.aliyun.com/zh/datahub/product-overview/what-is-datahub)、[产品文档](https://help.aliyun.com/zh/datahub/)）。本页是 ROS 原生模板中 DataHub 资源的选型入口，覆盖 `ALIYUN::DATAHUB::Project` 与 `ALIYUN::DATAHUB::Topic`；这不表示 DataHub 仅有这两类资源，模板层判断也不代表库存、权限、部署或运行时状态已验证。

## 资源与核心选型

- `ALIYUN::DATAHUB::Project`：DataHub 项目，可独立创建的顶层容器，用于组织一组主题，不依赖 Topic；项目本身只是容器，承接链路前按第 1 项顺序核对地域与上下游适配（[Project 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)）。
- `ALIYUN::DATAHUB::Topic`：数据主题，是发布与订阅的数据单元，必须通过 `Properties.ProjectName` 归属一个项目；该项目可同栈创建，也可以是已存在的真实项目（[Topic 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。

设计模板时先明确以下选择：

1. **前置核对与链路适配（Project 选型前提）**：能建项目不等于链路可行，按决策先后核对：①目标地域在官方支持列表内（清单只读[DataHub 项目配置迁移与既有项目保护](knowledge://clouds/aliyun/products/datahub/project-config-migration.md)「迁移前核对项」的「地域支持」一条）；②按链路实际流向逐段核对上游写入方式与下游消费/分发适配，两端都确认适配才选用 DataHub；③再进入第 2–4 项结构性选择。按序清单、官方上下游事实与“官方明确适配/未列出需核实”判定见[DataHub 项目适用场景与上下游链路适配](knowledge://clouds/aliyun/products/datahub/project-scenario-fit.md)，不必先通读其余专题。
2. **项目来源与传参输出**：新建项目可在同栈创建主题；复用已有项目则只声明 Topic，且不引用栈内未声明的 Project 输出。参数化 Topic 时先区分属性名与调用方指定的参数名：显式绑定优先，仅其余未绑定输入按“逻辑 ID + 属性原名”默认命名且同用途不重复。输出只经 `Fn::GetAtt` 读取 Topic 官方 `ProjectName`、`TopicName`，输出名不是返回属性。依赖写法、必填与条件字段、反例与逐项复核见[创建与复用 DataHub 项目和主题](knowledge://clouds/aliyun/products/datahub/create-project-topic.md)。
3. **主题名称定名**：新建主题可按官方约束重新选名；若目标是沿用或对照既有主题名，必须逐字符保持大小写——官方明确主题名中的英文字母区分大小写，大小写变化即名称取值变化，不得当作无损改名或推断云端复用/覆盖；参数校验不得为对齐项目命名而强制小写，云端创建/更新行为未核实时只列核实入口。新建/沿用分流、逐字符核对、参数校验边界与待核实项见[DataHub 主题名称大小写敏感与命名规范化](knowledge://clouds/aliyun/products/datahub/topic-name-case.md)。
4. **主题记录形态**：带字段结构的结构化数据选 `TUPLE`，非结构化数据选 `BLOB`；该选择决定 `RecordSchema` 是否必须提供，`Lifecycle` 与 `ShardCount` 仅在业务需要时启用。选型与存储配置见[选择 DataHub Topic 记录类型与存储配置](knowledge://clouds/aliyun/products/datahub/select-record-type.md)。
5. **存量项目处置**：`ProjectName` 与 `Comment` 均必填且官方标注不允许更新，“纳管已有项目”与“改名/改描述”是两条不同路径，承载数据与主题的既有项目默认保留。取舍、核实步骤、支持地域与命名核对见[DataHub 项目配置迁移与既有项目保护](knowledge://clouds/aliyun/products/datahub/project-config-migration.md)。
6. **主题建成后的变更与扩容**：Topic 全部属性官方均标注不允许更新，建成后改属性不得按原地更新规划，先核实云端实际更新行为，再决定服务侧渠道或新建主题迁移；服务侧“吞吐动态伸缩”与模板属性更新是两条独立路径。不可更新属性清单、服务侧伸缩与生命周期/描述修改渠道、核实步骤与迁移保护见[DataHub 主题配置变更与扩容排查](knowledge://clouds/aliyun/products/datahub/topic-config-change.md)。

读取顺序：创建与草稿修复（资源类型、逻辑 ID 绑定、必填属性、参数类型、`Ref`/`Fn::GetAtt` 绑定、条件与输出）只需本页加第 2 项创建与复用专题，按本页直链读取即可，不必先枚举目录或检索文件名；参数化 Topic 或参数、输出校验失败时优先读该专题的「传参与输出」小节（含绑定优先级、默认命名、单一取值分流、条件与输出名/返回属性边界、逐项复核顺序与反例）；主题名称需沿用或对照既有名称、或准备统一大小写时再读第 3 项命名专题；涉及记录形态或容量取值再读第 4 项记录类型专题。地域或链路适配类问题按第 1 项适用场景专题的按序清单直链定位：地域清单只读迁移专题「迁移前核对项」的「地域支持」一条，上下游事实与判定只读适用场景专题的「官方明确的上下游事实」「链路适配判断：两条路径」两节，确认适配后再进入第 2–4 项，不必先通读各专题；第 5、6 项专题按需读取，不是创建阶段的必读页。

## 字段核对与导航

- 本页与专题已核实的字段可直接使用；未覆盖、存疑或疑似版本差异的字段以上方两类资源的官方定义为准。调用方明确绑定的资源逻辑 ID、参数名、引用目标与字段范围优先于本页示例和共享规范的通用推荐。两类资源的必填属性与可用输出已在[创建与复用 DataHub 项目和主题](knowledge://clouds/aliyun/products/datahub/create-project-topic.md)核实，本目录官方 URL 记录出处、不要求联网打开。绑定与命名级联核对、“不另加元数据”的覆盖范围与参数校验对齐写法同样见该专题。
- 共享 Wiki 按需读取：涉及条件函数、参数元数据（`AssociationProperty`、`Label`、分组）或本目录专题未覆盖的常用函数细节时，查[ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)与[template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)；本目录专题已核实的绑定、命名与传参写法可直接使用，简单创建任务不必先通读共享页。产品归属不明时查[产品导航 index.md](knowledge://clouds/aliyun/products/index.md)。
