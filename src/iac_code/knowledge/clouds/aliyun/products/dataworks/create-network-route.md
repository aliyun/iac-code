# 创建 DataWorks 网络路由

返回[大数据开发治理平台 DataWorks 产品入口](knowledge://clouds/aliyun/products/dataworks/dataworks.md)。资源定义见[`ALIYUN::DataWorks::Route`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-route)。

本页用于新建 DataWorks 网络路由、条件创建下的生效核对，以及首次创建即失败时的必填属性、参数类型、引用绑定与输出取值核对。既有路由迁入、接管或保护评估先转[迁移既有 DataWorks 网络路由](knowledge://clouds/aliyun/products/dataworks/migrate-network-route.md)；已创建路由在栈更新时变更失败，转[排查 DataWorks 网络路由变更失败](knowledge://clouds/aliyun/products/dataworks/network-route-update-troubleshooting.md)。

创建期参数或输出报错时，先核对 `DestinationCidr`/`NetworkId` 的明确绑定与类型，再核对下游路由 ID 是否读取 `RouteId`；仍不匹配再查当前官方 schema，不要先改资源类型或补无关依赖。

只处理 Route 时不必再读工作空间专题：Route 与 Project 的输入字段、输出名差异已在下文列出。

## 何时创建与选择网络来源

- `ALIYUN::DataWorks::Route` 仅用于 DataWorks 网络资源的目的路由，不是通用 VPC 路由表资源；普通 VPC 路由需求改用网络产品对应的 ROS 类型。
- 需要为 DataWorks 网络资源创建目的路由时，声明 `ALIYUN::DataWorks::Route`；必填属性为 `DestinationCidr` 与 `NetworkId`。
- 复用已有网络资源时，传入已确认的网络资源 ID，用 `Type: Number` 参数或整数值绑定 `NetworkId`，不要为了引用已有网络而新建网络资源。复用网络 ID 只是确定新路由所属网络，不等于接管该网络下既有路由。
- 网络资源需要同栈创建时，先查询该网络资源类型的官方 schema，确认可用输出和引用方式；只有确认输出是网络资源 ID 后，才用 `Ref` 或 `Fn::GetAtt` 建立隐式依赖。不要把工作空间 ID、路由 ID 或其他资源 ID 直接当作 `NetworkId`。
- 仅在存在真实顺序要求且隐式引用不足时使用 `DependsOn`，不要为无关资源添加依赖。

## 字段与创建时决策

- `DestinationCidr` 是必填 string，表示基于目的地的路由 CIDR 地址块；用参数承载时该参数 `Type` 为 `String`，引用目标应是承载 CIDR 取值的参数，不要误引同模板中语义不同的其他业务参数。调用方明确改用另一输入承载 CIDR 时按该绑定引用，不按参数名相似度推断；未被引用的原参数可保留，其存在不改变取值来源。同一规则适用于 `NetworkId`：两个必填属性语义与类型不同，各自引用真正承载其取值的输入，不得共用同一参数或互相替代。官方资源定义未给出额外校验规则；具体 CIDR 取值以网络设计为准，不把摘录当作完整白名单。
- `NetworkId` 是必填 integer，表示路由所属网络资源 ID。JSON 中不要写成字符串；引用参数时参数 `Type` 应为 `Number`，不要按“网络/VPC ID 通常是字符串”的直觉把它改成 `String`。网络来源必须创建前确定，不能留待栈更新改绑。
- `DwResourceGroupId` 是可选 string，表示路由所属资源组 ID。资源组归属必须创建前确定，不要留待栈更新时补写或改绑。它与 Project 的 `ResourceGroupId` 字段名不同，不可互换；也不等同于 `ALIYUN::DataWorks::ResourceGroupRelation` 必填的 `ResourceGroupId`（绑定到空间的资源组唯一标识），路由归属与空间绑定是两回事，见[工作空间与资源组关联](knowledge://clouds/aliyun/products/dataworks/workspace-resource-group-relation.md)。
- 官方资源正文的属性表只列出上述三项；不要把 Project 的 `ProjectIdentifier`、`ResourceGroupId`、`Tags` 等输入误用到 Route，也不要把 `RouteId`、`ResourceId`、`CreateTime` 等返回值当作可写属性。未列出的字段先查当前官方资源定义，不按 API 参数名补写。
- Route 官方属性表未列出对象或列表类可写属性，不要为 Route 虚构 Json 参数或把 Project 的 `Tags` 结构搬过来；通用参数映射规则见[ROS 参数（Parameters）语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)。
- 参数必填性由“不提供 `Default`”表达：创建栈时未传值且无默认值会报错。官方参数字段 `Required` 只在前端体现效果，并不影响参数校验，不能用它替代无默认值来表达必填；调用方未要求时不额外添加参数字段。参数定义只写明确要求的字段：调用方要求最小字段集时，参数只保留 `Type` 与其明确要求的校验或元数据，不默认补 `Description`、`Default`、`Required`、`AllowedValues`；其余字段先按[ROS 参数（Parameters）语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)核对。
- 必填项以官方属性表的“必须”列为准：常规路径只需 `DestinationCidr` 与 `NetworkId`。`GetResourceType` 摘要提示其他部署模式可能存在条件必选项；仅在采用非默认部署形态或创建报必填属性缺失时查[当前资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-route)，不预先补写未确认字段。
- 允许更新标记与变更失败分流见[排查 DataWorks 网络路由变更失败](knowledge://clouds/aliyun/products/dataworks/network-route-update-troubleshooting.md)。

## 输出与条件创建

可用 `Fn::GetAtt` 输出包括 `RouteId`、`ResourceId`、`CreateTime`、`DestinationCidr`、`NetworkId`、`DwResourceGroupId`。

- `RouteId` 是路由 ID；`ResourceId` 是路由所属网络资源的标识符；`NetworkId` 是路由所属网络资源 ID。三者语义不同，不得互换。
- Route 的返回清单不含 `Id`，不要套用 Project 的工作空间 ID 输出名。下游需要路由 ID 时，用 `Fn::GetAtt` 读取资源创建后返回的 `RouteId`，不要以回显输入参数代替资源返回值。已核实的官方摘录未给出 `Ref` 对 Route 的返回语义；依赖 `Ref` 前先查询当前 schema。
- 调用方明确给定资源逻辑 ID 或输出名时逐项照办，不得按类型语义把逻辑 ID 改成类型短名；`Fn::GetAtt` 的资源名必须是模板中声明的逻辑 ID（调用方指定时即该值），属性名须在创建返回清单内（路由 ID 为 `RouteId`）。擅自改逻辑 ID 会连带破坏输出引用与下游绑定。
- 上述返回清单属于创建型 Route；只读查询类资源支持的返回属性须另行核对对应官方定义，不互相套用。
- 条件创建只在调用方明确要求按条件创建或跳过路由时使用；模板中存在环境条件定义本身不改变 Route 的必填属性与返回属性，也不要求给资源或输出附加条件。按条件创建或跳过路由时，资源与读取其属性的输出使用同一条件，避免资源被跳过后输出仍尝试取属性。通用条件写法见[ROS 条件（Conditions）语法](https://help.aliyun.com/zh/ros/user-guide/conditions)。

## 条件创建下的生效核对

条件只决定本次部署是否创建 Route，不改变字段可更新性与返回属性；仅适用于调用方明确用 ROS `Conditions` 决定“创建或跳过路由”的部署，无条件部署不套用。先满足上文“资源与读取其属性的输出使用同一条件”，再按实际求值分支核对。依据为[官方 Route 返回清单与允许更新标记](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-route)：返回值与允许更新标记只能核对创建信息和字段是否属于可更新范围，不证明路由已在云端生效或数据集成已连通。

- **会创建的分支**：创建前定稿 `NetworkId`（integer 型网络资源 ID）与可选 `DwResourceGroupId`；二者不可更新，创建后不能补写或改绑，仅 `DestinationCidr` 允许更新。部署完成后，只使用官方返回清单 `RouteId`、`NetworkId`、`DwResourceGroupId`、`DestinationCidr`、`ResourceId`、`CreateTime` 核对创建信息，确认其与模板输入、归属决策和网络设计一致。这些回显只说明创建信息被返回，不得据此宣称路由已生效、流量已按目的网段转发或数据集成可达；实际是否按网络设计生效，须向产品侧核对路由状态与连通性（查询入口：[DataWorks 官方文档](https://help.aliyun.com/zh/dataworks/)）。未核实前的结论只能是“已创建，待生效验证”，不把输出回显写成验收结论。
- **条件跳过的分支**：以条件表达式和本次参数取值确认条件求值为 false，并确认资源与读取其属性的输出使用同一条件；该分支不创建路由，也不产生路由返回。无路由输出本身不是创建失败：不读取路由输出验收，也不据此原样重试或删栈重建，更不为取得输出补写或改绑不可更新的 `NetworkId` 与 `DwResourceGroupId`。若部署本身报错，再按报错排查；仅条件跳过不触发路由创建核对，也不重试。条件后续切换为创建时的部署、替换与连通行为未在官方资源正文给出，不推断云端路由状态；确需切换时先核对当前变更集与产品侧路由状态。

## 易错边界

- 若网络资源类型不在本目录覆盖范围，必须查询其 schema 后再写引用；不能凭字段名或 API 参数推断 ROS 层级。
- 把普通 VPC 路由需求误用 DataWorks Route，或把 `RouteId`、`ResourceId`、`NetworkId` 混用，都会导致下游引用错误对象。
