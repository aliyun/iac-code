# 阿里云流数据处理平台 DataHub

DataHub 是阿里云的流式数据（Streaming Data）处理平台，提供流式数据的发布（Publish）、订阅与分发能力，适合把上游事件流接入实时分析与消费应用（[产品概述](https://help.aliyun.com/zh/datahub/product-overview/what-is-datahub)、[产品文档](https://help.aliyun.com/zh/datahub/)）。本页是 ROS 原生模板中 DataHub 资源的选型入口，覆盖 `ALIYUN::DATAHUB::Project` 与 `ALIYUN::DATAHUB::Topic`；这不表示 DataHub 仅有这两类资源，模板层判断也不代表库存、权限、部署或运行时状态已验证。

## 资源与核心选型

- `ALIYUN::DATAHUB::Project`：DataHub 项目，可独立创建的顶层容器，用于组织一组主题，不依赖 Topic（[Project 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-project#concept-2478123)）。
- `ALIYUN::DATAHUB::Topic`：数据主题，是发布与订阅的数据单元，必须通过 `Properties.ProjectName` 归属一个项目；该项目可同栈创建，也可以是已存在的真实项目（[Topic 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)）。

设计模板时先明确以下选择：

1. **项目来源**：新建项目并在同栈创建主题，或复用已有项目、只声明主题；“Topic 必须归属某个 Project”是产品约束，“必须同模板创建 Project”不是。两种做法的依赖写法、必填字段、命名与输出约束、传参决策见[创建与复用 DataHub 项目和主题](knowledge://clouds/aliyun/products/datahub/create-project-topic.md)。
2. **主题记录形态**：带字段结构的结构化数据选 `TUPLE`，非结构化数据选 `BLOB`；该选择决定 `RecordSchema` 是否必须提供，`Lifecycle` 与 `ShardCount` 仅在业务需要时启用。选型与存储配置见[选择 DataHub Topic 记录类型与存储配置](knowledge://clouds/aliyun/products/datahub/select-record-type.md)。
3. **存量项目处置**：`ProjectName` 与 `Comment` 均必填且官方标注不允许更新，“纳管已有项目”与“改名/改描述”是两条不同路径，承载数据与主题的既有项目默认保留。取舍、核实步骤、支持地域与命名核对见[DataHub 项目配置迁移与既有项目保护](knowledge://clouds/aliyun/products/datahub/project-config-migration.md)。
4. **主题建成后的变更与扩容**：Topic 全部属性（含 `ShardCount`、`Lifecycle`、`RecordType`、`RecordSchema`、`Comment`）官方均标注不允许更新；产品概述的“吞吐动态伸缩”是服务能力，服务侧伸缩与生命周期/描述修改另有官方渠道，与模板属性更新是两条独立路径。建成后改属性不得按原地更新规划，先经变更预览或隔离测试栈核实云端实际更新行为，再决定服务侧渠道或新建主题迁移。分流与迁移保护见[DataHub 主题配置变更与扩容排查](knowledge://clouds/aliyun/products/datahub/topic-config-change.md)。

读取顺序：创建阶段的新建与草稿修复（资源类型、必填属性、参数类型、`Ref`/`Fn::GetAtt` 绑定、条件与输出）只需本页加第 1 项的创建与复用专题，涉及记录形态或容量取值再读第 2 项的记录类型专题；第 3、4 项的迁移与建成后变更专题按需读取，不是创建阶段的必读页。

## 字段核对与导航

- 本页与专题已核实的字段可直接使用；未覆盖、存疑或疑似版本差异的字段以上方两类资源的官方定义为准。`GetResourceType` 与文档检索的查法、元数据瞬时失败的重试与离线退回处理见[创建与复用 DataHub 项目和主题](knowledge://clouds/aliyun/products/datahub/create-project-topic.md)。
- 生成模板前先读共享 Wiki：ROS 原生模板实践与常用函数见[ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)，参数规范（`AssociationProperty`、`Label`、分组）见[template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)；产品归属不明时查[产品导航 index.md](knowledge://clouds/aliyun/products/index.md)。
