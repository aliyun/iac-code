# 云速搭 CADT（BPStudio）

云速搭 CADT（Cloud Architect Design Tools）是阿里云的自助式云架构管理产品：提供大量预制应用架构模板，也支持拖拽方式自定义云上架构，对架构方案的成本、部署、运维、回收做全生命周期管理（[产品概述](https://help.aliyun.com/zh/cadt/product-overview/what-is-cadt)）。在 ROS 中，CADT 对应 `BPStudio` 系列资源，覆盖创建应用、查询模板、按应用 ID 查询已有应用详情三类操作。本页给出选型结论与关键约束，配置细节与局部示例见同目录专题。

## 核心选型

先分清「创建还是只读查询、查询对象是模板还是应用」：

- **创建应用：`ALIYUN::BPStudio::Application`**。把一个已存在的 CADT 模板落地为新应用，会产生云资源。必填 `TemplateId`（已存在的 CADT 模板 ID，是应用对模板标识的依赖）、`TopoUrl`（拓扑文件 Topo.json 的 OSS 地址）、`ImageUrl`（架构图片的 OSS 地址），缺任一项不满足 schema 约束；`ApplicationName`、`ResourceGroupId` 可选，仅在需要自定义应用名或指定资源组时写入。三项必填值可由调用方参数直接提供，也可先查询模板再引用数据源输出。依赖、取值方式与先查后建示例见[创建 CADT 应用与查询模板](knowledge://clouds/aliyun/products/cadt/create-application.md)（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bpstudio-application)）。
- **查询模板：`DATASOURCE::BPStudio::Template`**。按必填查询条件 `TemplateId` 只读查询已有模板的元数据（名称、图片与拓扑 OSS 地址等），不创建云资源，常作为创建应用时模板标识与 OSS 地址的来源，避免硬编码。`RefreshOptions` 可选，其默认值未在离线官方材料中确认，依赖默认行为前先查官方 schema。属性要点与示例见[创建 CADT 应用与查询模板](knowledge://clouds/aliyun/products/cadt/create-application.md)（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-bpstudio-template)）。
- **查询已有应用详情：`DATASOURCE::BPStudio::Application`**。用户已有 CADT 应用（本栈、其他栈或控制台创建均可），需在模板中读取其状态、名称、资源组等详情用于输出或供其他资源引用时使用。必填查询条件 `ApplicationId`；只读，不创建、修改或部署应用。`RefreshOptions` 可选，默认 `Never`（栈更新时不刷新数据源），显式设为 `Always` 才在每次栈更新时重新查询。该数据源没有环境或模式属性，「只在某个环境查询」由模板参数与条件表达，资源与引用它的输出使用同一条件。可用输出范围、刷新取舍、条件启用与最小查询片段见[按应用 ID 查询应用详情](knowledge://clouds/aliyun/products/cadt/query-application-details.md)（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-bpstudio-application)）。

三者不可混用：创建应用产生新应用；两个数据源分别以 `TemplateId`、`ApplicationId` 为键做只读查询，查询对象与可用输出各不相同。复用已有资源选对应数据源；同栈新建应用选 `ALIYUN::BPStudio::Application` 并让其依赖模板标识，同栈新建的应用直接引用创建资源的 `Fn::GetAtt` 输出即可，无需再引入详情数据源。调用方参数直接提供与先查询后引用两种取值方式均有效，按实际需求选择，不是产品层面的强制顺序。

## 关键约束与易错边界

- 三个类型的 `Fn::GetAtt` 输出列表不可互换，第二个元素必须在目标资源的输出属性列表内：创建资源有 `TemplateId` 而无 `Status`，应用详情数据源有 `Status` 而无 `TemplateId`，`TopoUrl`、`TemplateName` 等模板元数据只能取自模板数据源。逐项输出列表见对应专题。
- 两类数据源均只读，不能替代创建；`ApplicationId` 与 `TemplateId` 是不同查询键，误填会查错对象。数据源输入属性与同名输出属性含义不同：输入是查询条件，输出是查询结果；应用的 `TemplateId` 是创建依赖。引用时写清目标资源的逻辑 ID。
- 两类数据源的 `RefreshOptions` 均仅接受 `Never`、`Always`，枚举外取值不合规。应用详情数据源默认 `Never` 有官方文档明确；模板数据源的默认值与 `Always` 完整语义未在离线官方摘录中给出，不得由前者类推。
- 任一必填属性缺失均不满足 schema 约束。`ImageUrl`/`TopoUrl` 是 OSS 地址字符串，不得虚构地址取值。
- 数据源回读的 `Status` 只是 CADT 记录的应用状态，不代表资源部署成功或运行时健康。编写模板阶段无法确认应用与模板是否存在、OSS 对象是否可访问、权限是否足够，这些需在 CADT 控制台与官方文档核对，不能据本页说明宣称已验证。

## 字段确认入口

未覆盖字段、嵌套结构或版本差异，查 ROS `GetResourceType`（输入完整资源类型名）或专题内的官方资源文档；仍无法确认时明确说明未确认，不凭字段名或 API/SDK 参数推断 ROS 层级与取值。
