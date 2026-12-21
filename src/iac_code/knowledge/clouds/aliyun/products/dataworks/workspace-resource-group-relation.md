# 工作空间与资源组关联

返回[大数据开发治理平台 DataWorks 产品入口](knowledge://clouds/aliyun/products/dataworks/dataworks.md)，入口侧结论见[绑定一次决策](knowledge://clouds/aliyun/products/dataworks/dataworks.md#既有空间与资源组绑定一次决策)。资源定义见[`ALIYUN::DataWorks::ResourceGroupRelation`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-resourcegrouprelation)。

**先判诉求与既有绑定归属，再按节取用，不必通读**：既有绑定配置入栈、改绑或归属不明 → 先读[既有绑定迁移决策](knowledge://clouds/aliyun/products/dataworks/migrate-resource-group-relation.md#既有绑定迁移决策)，不先读创建前定稿；栈新建绑定但字段或引用未定 → 直读[创建前定稿](#创建前定稿两项必填输入)；调用方写明由栈新建/配置、未提既有绑定，且已给定全部输入、类型、命名与引用规则 → 入口结论即全部事实，本页不必读。自拟条件或输出引用读[引用与条件一致性](#无返回属性时的引用与条件一致性)；提交后报错或结果不明 → [绑定提交排查](knowledge://clouds/aliyun/products/dataworks/workspace-resource-group-relation-troubleshooting.md)。空间字段见[创建 DataWorks 工作空间](knowledge://clouds/aliyun/products/dataworks/create-workspace.md)，空间排查见[排查 DataWorks 工作空间创建与配置失败](knowledge://clouds/aliyun/products/dataworks/workspace-troubleshooting.md)，路由资源组归属见[创建 DataWorks 网络路由](knowledge://clouds/aliyun/products/dataworks/create-network-route.md)。资源组创建见[创建 DataWorks 通用资源组](knowledge://clouds/aliyun/products/dataworks/create-resource-group.md)；解绑与删除/删栈语义未核实，不扩展。

## 何时建立关联，何时不建

- 官方正文的用途是“关联资源组到某个工作空间”。需要让已确认的资源组作用于指定工作空间时（含同栈新建空间后的首次绑定），声明独立的 `ALIYUN::DataWorks::ResourceGroupRelation`；它只表达绑定关系，不是 Project 或 Route 的属性。
- 该类型不创建工作空间，也不创建资源组：空间由 `ALIYUN::DataWorks::Project` 创建或已由外部流程建成，资源组须已存在且唯一标识已确认，或由同栈对应资源创建并先核对其输出与依赖；关联不替代两者的生命周期管理。
- 只配置网络路由或无空间与资源组绑定需求时不补建关联；关联不是路由的配套前置资源，Route 必填属性不含空间标识。
- 只需引用既有空间 ID 时不补建 Project；只做空间自身配置、不涉及绑定时也不补建关联。

## 创建前定稿两项必填输入

本节仅用于栈新建绑定；既有绑定入栈或改绑先走[迁移决策](knowledge://clouds/aliyun/products/dataworks/migrate-resource-group-relation.md#既有绑定迁移决策)。官方属性表只列出 `ProjectId` 与 `ResourceGroupId`，均必填、不可更新，类型与拼写已按[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-resourcegrouprelation)核实：

- `ProjectId`：Integer，要绑定的工作空间 ID。用参数承载时 `Type` 为 `Number`，不写成字符串；不用工作空间标识 `ProjectIdentifier`、显示名、资源组 ID 或路由 ID 顶替。复用既有空间时传已确认的整数 ID。
- `ResourceGroupId`：String，资源组唯一标识。用参数承载时 `Type` 为 `String`；不用空间 ID、路由 ID、资源组名称或业务开关参数代替，不凭格式猜值。
- 绑定双方创建前一次确认：不计划“先建关联、后补绑空间或资源组”，也不计划创建后靠栈更新换空间或换资源组。同栈新建资源组时，先按[创建 DataWorks 通用资源组](knowledge://clouds/aliyun/products/dataworks/create-resource-group.md)定稿付费模式、网络默认绑定与 `Spec` 条件，再把其 `Id` 作为本资源输入。
- 承载这两项输入的参数只写调用方要求的字段：必填用“不设 `Default`”表达，创建栈时未传值且无默认值即报错；`Required` 仅在前端体现、不影响参数校验，调用方未点名时写 `Required: true` 是多加的参数字段，不因同时无 `Default` 合规；参数只保留 `Type` 与调用方明确要求的校验或元数据。通用写法见[ROS 参数（Parameters）语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)与[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- 属性表未列出的字段不补造：不按 DataWorks OpenAPI 参数名（如 `ResourceGroupType`）或印象添加 ROS 属性或输入参数。`GetResourceType` 或文档检索临时不可用不等于字段不受支持，也不凭记忆补字段；非默认部署形态或创建报必填属性缺失时才查[当前资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-resourcegrouprelation)。本页不是完整校验白名单。

## 同名 ResourceGroupId 不等价

字段名相近但语义不同，不得互相替代或据名称推断等价：

- `ALIYUN::DataWorks::ResourceGroup` 的 `ResourceGroupId`：可选，阿里云资源组 ID，表示归属，允许更新；不是该资源创建返回的 DataWorks 资源组 `Id`，也不是绑定到工作空间的标识，见[创建 DataWorks 通用资源组](knowledge://clouds/aliyun/products/dataworks/create-resource-group.md)。
- 本类型的 `ResourceGroupId`：绑定到空间的资源组唯一标识，String，必填且不可更新。
- `ALIYUN::DataWorks::Project` 的 `ResourceGroupId`：可选，工作空间所在资源分组，ROS 侧不可更新；它与产品侧“任务运行使用的 DataWorks 资源组 / 阿里云资源管理资源分组”的映射尚未核实，见[创建 DataWorks 工作空间](knowledge://clouds/aliyun/products/dataworks/create-workspace.md)。
- `ALIYUN::DataWorks::Route` 的 `DwResourceGroupId`：可选 String，表示路由所属资源组归属，不可更新，只影响路由归属，见[创建 DataWorks 网络路由](knowledge://clouds/aliyun/products/dataworks/create-network-route.md)。
- 官方正文只写“资源组唯一标识”，未说明属于哪一类资源组：传值前按目标环境、官方资源定义与产品文档确认，不靠同名在四者间搬运取值，也不认为声明关联就改写了空间或路由上的资源组字段。

## 无返回属性时的引用与条件一致性

- `Fn::GetAtt` 对该类型无返回值：下游不得从关联取输出，也不要虚构 `RelationId`、`Id`、`ResourceGroupId` 等“关联输出”。需要空间 ID 时回到 Project 的创建返回，需要资源组标识时回到已确认的资源组来源；关联关系不是任何 ID 的新来源。
- 官方正文未给出 `Ref` 对该类型的返回语义。调用方要求输出直接引用资源逻辑 ID 时，按指定写 `Ref`，不必先查证其语义；不据此推断可用属性，也不把输入参数回显当作资源返回值。仅在需要知道 `Ref` 返回什么（如作下游 ID 来源）时查当前 schema。
- 按条件创建或跳过关联时，复用调用方指定的条件名，资源与相关输出使用同一条件，避免资源被跳过后输出仍尝试取值；同栈空间也按条件创建时，关联沿用同一条件，避免空间被跳过时关联仍被创建。通用写法见[ROS 条件（Conditions）语法](https://help.aliyun.com/zh/ros/user-guide/conditions)。

## 输入、输出与易错边界

- 输入参数问题逐个资源核对：调用方明确绑定优先，其余参数命名与下游引用按调用方约定；检查是否误用另一资源的输入，如把 `ProjectIdentifier`、Route 的 `NetworkId`/`DwResourceGroupId` 或业务开关参数绑到关联输入，属性名以本资源属性表为准。调用方改用新输入后，要求保留的旧参数不删除、不改名。
- 类型错误核对 `ProjectId` 为 Integer（参数 `Number`）、`ResourceGroupId` 为 String；不按“ID 通常是字符串”的直觉改类型，也不用 `ProjectIdentifier` 或输入回显顶替整数空间 ID。
- 输出错误核对目标资源自身的返回清单：关联无 `Fn::GetAtt` 返回值，不作下游 ID 来源；Project 与 Route 的创建返回见各自创建专题，创建资源与只读查询各自支持的返回属性分别核对，不互相套用。
- 选型类误判：把关联当成空间或资源组的创建资源、给只有路由需求的模板补建关联、漏读两项输入均不可更新而计划创建后补绑、改绑或换空间/换资源组。
- 字段类误判：把 `ResourceGroupId` 写成 Route 的 `DwResourceGroupId` 或与 Project 同名字段互换；凭 API 参数名补造 `ResourceGroupType` 等属性与参数；给必填参数补写 `Required: true` 而非仅不设 `Default`。
- 迁移类误判：把声明关联当作接管既有绑定，认定重复声明幂等或删栈即解绑，承诺未核实的既有绑定、解绑/删除与改绑能力，或仅凭栈输出与栈事件成功验收迁移、不核对产品侧绑定现状。
