# 工作空间与资源组关联

返回[大数据开发治理平台 DataWorks 产品入口](knowledge://clouds/aliyun/products/dataworks/dataworks.md)。资源定义见[`ALIYUN::DataWorks::ResourceGroupRelation`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-resourcegrouprelation)。

本页处理“把资源组绑定到工作空间”的选型、创建前确认与引用边界，含同栈新建工作空间后的首次关联。空间自身字段与输出见[创建 DataWorks 工作空间](knowledge://clouds/aliyun/products/dataworks/create-workspace.md)，空间侧创建或更新报错、结果不明与配置漂移见[排查 DataWorks 工作空间创建与配置失败](knowledge://clouds/aliyun/products/dataworks/workspace-troubleshooting.md)，路由的资源组归属见[创建 DataWorks 网络路由](knowledge://clouds/aliyun/products/dataworks/create-network-route.md)。资源组本身的创建、既有绑定的纳管与解绑不在已核实范围内。

## 何时建立关联，何时不建

- 官方正文的用途是“关联资源组到某个工作空间”。需要让已确认的资源组作用于指定工作空间时（含同栈新建空间后的首次绑定），声明独立的 `ALIYUN::DataWorks::ResourceGroupRelation`；它只表达绑定关系，不是 Project 或 Route 的某个属性，也不是只读查询。
- 该类型不创建工作空间，也不创建资源组：空间由 `ALIYUN::DataWorks::Project` 创建或已由外部流程建成，资源组须已存在且唯一标识已确认，或由同栈对应资源创建并先核对其输出与依赖；关联不替代两者的创建与生命周期管理。
- 只配置 DataWorks 网络路由，或业务没有空间与资源组绑定需求时，不补建关联。Route 的常规必填属性是 `DestinationCidr` 与 `NetworkId`，不含空间标识，关联不是路由的配套前置资源。
- 只需引用既有空间 ID 时不为此补建 Project；只做空间自身配置、不涉及资源组绑定时也不补建关联。

## 创建前定稿两项必填输入

官方属性表只列出 `ProjectId` 与 `ResourceGroupId`，均必填且均不允许更新（[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-resourcegrouprelation)）：

- `ProjectId`：Integer，要绑定的工作空间 ID。用参数承载时 `Type` 为 `Number`，不写成字符串；不用工作空间标识 `ProjectIdentifier`、显示名、资源组 ID 或路由 ID 顶替。复用既有空间时传入已确认的整数型空间 ID。
- `ResourceGroupId`：String，资源组唯一标识。用参数承载时 `Type` 为 `String`；不用空间 ID、路由 ID、资源组名称或业务开关参数代替，也不凭格式猜测取值。
- 绑定双方必须创建前一次确认：不要计划“先建关联、后补绑空间或资源组”，也不要计划创建后靠栈更新换空间、换资源组。
- 同栈新建空间时，先按[创建 DataWorks 工作空间](knowledge://clouds/aliyun/products/dataworks/create-workspace.md)核对工作空间 ID 的输出名与整数语义（输出名的文档差异与取舍以该页为准），确认取到整数型空间 ID 后再供 `ProjectId` 引用；引用 Project 输出即建立隐式依赖，仅真实顺序需求且引用不足时才用 `DependsOn`。输出名未被已核实返回清单覆盖或校验失败时查目标环境当前 schema，不改用标识或字符串替代。
- 承载这两项输入的参数只写调用方要求的字段：必填用“不设 `Default`”表达，官方参数字段 `Required` 只在前端体现效果、不影响参数校验，不能用它替代无默认值；通用写法见[ROS 参数（Parameters）语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)与[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- 属性表未列出的字段不补造：不要按 DataWorks OpenAPI 资源组相关接口的参数名（例如 `ResourceGroupType`）或印象添加 ROS 属性，也不要为臆造属性新增输入参数，那会同时写入模板不支持的字段和调用方未要求的输入。元数据查询（`GetResourceType`）或文档检索临时不可用不等于字段不受支持，也不构成凭记忆补字段的理由；采用非默认部署形态或创建报必填属性缺失时查[当前资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-resourcegrouprelation)，未列出的字段或约束不预先猜测，本页不是完整校验白名单。

## 同名 ResourceGroupId 不等价

字段名相近但语义不同，不得互相替代或据名称推断等价：

- 本类型的 `ResourceGroupId`：绑定到空间的资源组唯一标识，String，必填且不可更新。
- `ALIYUN::DataWorks::Project` 的 `ResourceGroupId`：可选，工作空间所在资源分组，ROS 侧不可更新；它与产品侧“任务运行使用的 DataWorks 资源组 / 阿里云资源管理资源分组”的映射尚未核实，见[创建 DataWorks 工作空间](knowledge://clouds/aliyun/products/dataworks/create-workspace.md)与[创建工作空间](https://help.aliyun.com/zh/dataworks/user-guide/create-a-workspace)。
- `ALIYUN::DataWorks::Route` 的 `DwResourceGroupId`：可选 String，表示路由所属资源组归属，不可更新，只影响路由归属，见[创建 DataWorks 网络路由](knowledge://clouds/aliyun/products/dataworks/create-network-route.md)。
- 官方正文只写“资源组唯一标识”，未说明属于哪一类资源组：传值前按目标环境与官方资源定义、产品文档确认，不靠字段同名在三者之间搬运取值，也不认为声明了关联就等于改写了空间或路由上的资源组字段。

## 无返回属性时的引用与条件一致性

- `Fn::GetAtt` 对该类型无返回值：下游不得从关联取输出，也不要虚构 `RelationId`、`Id`、`ResourceGroupId` 等“关联输出”。需要空间 ID 时回到 Project 的创建返回，需要资源组标识时回到已确认的资源组来源；关联关系不是任何 ID 的新来源。
- 官方正文未给出 `Ref` 对该类型的返回语义。调用方明确要求输出直接引用资源自身时，按其指定引用该资源的逻辑 ID，但不据此推断可用属性，也不把输入参数回显当作资源返回值；依赖 `Ref` 语义前先查当前 schema。
- 按条件创建或跳过关联时，资源与相关输出使用同一条件，避免资源被跳过后输出仍尝试取值；同栈空间也按条件创建时，关联沿用同一条件，避免空间被跳过时关联仍被创建。通用写法见[ROS 条件（Conditions）语法](https://help.aliyun.com/zh/ros/user-guide/conditions)。

## 输入与输出错误核对

- 输入参数问题逐个资源核对：调用方明确绑定优先，其余参数命名与下游引用按调用方约定；检查是否误用另一资源的输入，如把 `ProjectIdentifier`、Route 的 `NetworkId`/`DwResourceGroupId` 或业务开关参数绑到关联输入。本关联的资源组输入属性名是 `ResourceGroupId`，不是 Route 的 `DwResourceGroupId`，不借用另一资源的属性名承载本资源输入。
- 类型错误核对 `ProjectId` 为 Integer（参数 `Number`）、`ResourceGroupId` 为 String；不要因“ID 通常是字符串”的直觉把整数空间 ID 改成 String。
- 输出错误核对目标资源自身的返回清单：关联无 `Fn::GetAtt` 返回值，Project 与 Route 的创建返回见各自创建专题；创建资源与只读查询各自支持的返回属性分别核对，不互相套用。

## 未核实能力与变更路径

- 未核实：既有绑定的查询、导入与纳管，解绑或删除时关系如何变化，是否支持改绑，同一空间与资源组能否重复绑定。不承诺“更新栈即可改绑”，也不承诺“删除关联即解绑资源组”。
- 需要变更绑定双方时，先从[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-resourcegrouprelation)确认当前属性与允许更新标记，从[DataWorks 产品文档](https://help.aliyun.com/zh/dataworks/)确认资源组与空间绑定的产品侧操作。确认前保留现状或仅引用已确认标识，不盲目删栈重建，也不反复改模板硬试。

## 易错边界

- 把关联当成空间或资源组的创建资源，或给只有路由需求的模板补建关联。
- 漏读两项输入均不可更新，计划创建后补绑、改绑或换空间/换资源组；`ProjectId` 写成字符串，或用 `ProjectIdentifier`、输入回显顶替整数空间 ID。
- 把 `ResourceGroupId` 写成 Route 的 `DwResourceGroupId` 或与 Project 的同名字段互换；凭 API 参数名补造 `ResourceGroupType` 等属性与参数，或用 `Required` 替代无默认值表达必填。
- 用 `Fn::GetAtt` 取关联输出或把关联当作下游 ID 来源；承诺未核实的既有绑定、解绑/删除与改绑能力。
