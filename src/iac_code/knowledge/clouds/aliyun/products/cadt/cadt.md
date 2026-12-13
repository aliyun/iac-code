# 云速搭 CADT（BPStudio）

云速搭 CADT（Cloud Architect Design Tools）是阿里云的自助式云架构管理产品：提供大量预制应用架构模板，也支持拖拽方式自定义云上架构，对架构方案的成本、部署、运维、回收做全生命周期管理（[产品概述](https://help.aliyun.com/zh/cadt/product-overview/what-is-cadt)）。在 ROS 中，CADT 对应 `BPStudio` 系列资源，覆盖创建应用、查询模板、按应用 ID 查询已有应用详情三类操作。本页给出选型结论与关键约束，配置细节与局部示例见同目录专题。

## 核心选型

先分清「创建还是只读查询、查询对象是模板还是应用」：

- **创建应用：`ALIYUN::BPStudio::Application`**。把一个已存在的 CADT 模板落地为新应用，会产生云资源。必填 `TemplateId`（已存在的 CADT 模板 ID，是应用对模板标识的依赖）、`TopoUrl`（拓扑文件 Topo.json 的 OSS 地址）、`ImageUrl`（架构图片的 OSS 地址），缺任一项不满足 schema 约束；`ApplicationName`、`ResourceGroupId` 可选，仅在需要自定义应用名或指定资源组时写入。三项必填值可由调用方参数直接提供，也可先查询模板再引用数据源输出。依赖、取值方式与先查后建示例见[创建 CADT 应用与查询模板](knowledge://clouds/aliyun/products/cadt/create-application.md)（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bpstudio-application)）。
- **查询模板：`DATASOURCE::BPStudio::Template`**。按必填查询条件 `TemplateId` 只读查询已有模板的元数据（名称、图片与拓扑 OSS 地址等），不创建云资源，常作为创建应用时模板标识与 OSS 地址的来源，避免硬编码。`RefreshOptions` 可选，其默认值未在离线官方材料中确认，依赖默认行为前先查官方 schema。属性要点与示例见[创建 CADT 应用与查询模板](knowledge://clouds/aliyun/products/cadt/create-application.md)（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-bpstudio-template)）。
- **查询已有应用详情：`DATASOURCE::BPStudio::Application`**。用户已有 CADT 应用（本栈、其他栈或控制台创建均可），需在模板中读取其状态、名称、资源组等详情用于输出或供其他资源引用时使用。必填查询条件 `ApplicationId`；只读，不创建、修改或部署应用；输入只有 `ApplicationId` 与 `RefreshOptions` 两项，绑定与命名核对见下方核对步骤。`RefreshOptions` 可选，默认 `Never`（栈更新时不刷新数据源），显式设为 `Always` 才在每次栈更新时重新查询。该数据源没有环境或模式属性，「只在某个环境查询」由模板参数与条件表达。可用输出范围、刷新取舍、条件启用与最小查询片段见[按应用 ID 查询应用详情](knowledge://clouds/aliyun/products/cadt/query-application-details.md)（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-bpstudio-application)）。

三者不可混用：创建应用产生新应用；两个数据源分别以 `TemplateId`、`ApplicationId` 为键只读查询，查询对象与可用输出各不相同。复用已有资源选对应数据源；同栈新建应用选 `ALIYUN::BPStudio::Application` 并依赖模板标识，其输出直接 `Fn::GetAtt` 引用，无需再引入详情数据源。调用方直接供值与先查询后引用均有效，按需求选择，不是产品强制顺序。

## 关键约束与易错边界

- 三个类型的 `Fn::GetAtt` 输出列表不可互换，`TopoUrl`、`TemplateName` 等模板元数据只能取自模板数据源；逐项输出列表见对应专题，引用前的核对见下方核对步骤。
- 两类数据源均只读，不能替代创建；`ApplicationId` 与 `TemplateId` 是不同查询键，误填会查错对象。数据源输入属性与同名输出属性含义不同：输入是查询条件，输出是查询结果；应用的 `TemplateId` 是创建依赖。引用时写清目标资源的逻辑 ID。
- 两类数据源的 `RefreshOptions` 均仅接受 `Never`、`Always`，枚举外取值不合规。应用详情数据源默认 `Never` 有官方文档明确；模板数据源的默认值与 `Always` 完整语义未在离线官方摘录中给出，不得由前者类推。
- 任一必填属性缺失均不满足 schema 约束。参数必填性只靠「不提供 `Default`」表达（未传值且无默认值时 ROS 报错）；`Required` 仅在控制台前端体现效果、不参与参数校验，调用方要求「必填参数」时无 `Default` 即已满足，不得为此写入。参数定义只保留调用方要求及类型、取值约束所需的字段，`Description`、`Label` 等说明性元数据虽合法可选，调用方未要求时不得自行补写（[Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。`ImageUrl`/`TopoUrl` 是 OSS 地址字符串，不得虚构地址取值。
- 数据源回读的 `Status` 只是 CADT 记录的应用状态，不代表资源部署成功或运行时健康。编写模板阶段无法确认应用与模板是否存在、OSS 对象是否可访问、权限是否足够，这些需在 CADT 控制台与官方文档核对，不能据本页说明宣称已验证。

## 应用详情查询的绑定与引用核对

调用方已指定参数名、或要求只在特定环境启用对已有应用的只读查询时，按下列顺序逐项核对 `DATASOURCE::BPStudio::Application`；判断口径与局部片段见[按应用 ID 查询应用详情](knowledge://clouds/aliyun/products/cadt/query-application-details.md)。

1. **属性名不等于参数名**：`ApplicationId`、`RefreshOptions` 是 `Properties` 下的属性键，参数名由调用方决定。调用方已指定参数名的属性直接 `Ref` 该参数并逐字沿用其名称；调用方只给出名称而未给出定义时，按该名称声明参数（类型随属性定义，必填则不写 `Default`），仍不得另起别名。专用参数直接承载该属性的单值：两个输入都是 String 标量，参数 `Type` 用 `String`，不包装成 Json 载荷再取键还原，也不为套用 `NoEcho` 而升格类型。
2. **显式绑定优先，禁止重复默认参数**：已被显式绑定的属性不得再生成默认命名参数；只有调用方未指定参数名的输入才按其给定的命名约定新建参数。反向核对每个已声明参数都被引用或为调用方明确要求，排除同一属性两个输入来源与未被消费的冗余参数，也不要把另一资源的输入键当作本资源的查询键。
3. **输出引用落在实际输出列表内**：`Fn::GetAtt` 第二个元素必须属于第一个元素逻辑 ID 对应类型的输出列表——详情数据源可取 `Status` 等五项而无模板标识输出，创建资源有 `TemplateId` 而无 `Status`，两者不可互换，五项名称见专题。输出用 `Fn::GetAtt` 读资源返回属性，不用 `Ref` 资源自身或输入参数替代返回值。
4. **条件启用范围一致**：数据源资源与引用它的输出使用同一条件名，`Condition` 与 `Type`、`Properties` 同级；只给资源加条件会让两者启用范围脱节。条件不免除参数供值，条件为假时无默认值参数仍需取值来源。
5. **三项分开核对**：条件启用范围、参数声明与供值、输出引用属性各自独立检查，任一项通过不能替代另一项；调用方未要求的条件、依赖、元数据或策略不自行添加。

## 字段确认入口

未覆盖字段、嵌套结构或版本差异，查 ROS `GetResourceType`（输入完整资源类型名）或专题内的官方资源文档；内置函数的适用对象查官方函数文档，不按函数名推断用途。仍无法确认时明确说明未确认，不凭字段名或 API/SDK 参数推断 ROS 层级与取值。
