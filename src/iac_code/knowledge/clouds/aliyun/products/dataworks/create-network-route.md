# 创建 DataWorks 网络路由

资源定义见[`ALIYUN::DataWorks::Route`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-route)。

迁移或接管见[迁移既有 DataWorks 网络路由](knowledge://clouds/aliyun/products/dataworks/migrate-network-route.md)，栈更新失败见[排查 DataWorks 网络路由变更失败](knowledge://clouds/aliyun/products/dataworks/network-route-update-troubleshooting.md)。

## 何时创建与选择网络来源

- `ALIYUN::DataWorks::Route` 仅用于 DataWorks 网络资源的目的路由，不是通用 VPC 路由表资源；普通 VPC 路由需求改用网络产品对应的 ROS 类型。

- 复用已有网络资源时，传入已确认的网络资源 ID，用 `Type: Number` 参数或整数值绑定 `NetworkId`，不要为了引用已有网络而新建网络资源。复用网络 ID 只是确定新路由所属网络，不等于接管该网络下既有路由。
- 网络资源需要同栈创建时，先查询该网络资源类型的官方 schema，确认可用输出和引用方式；只有确认输出是网络资源 ID 后，才用 `Ref` 或 `Fn::GetAtt` 建立隐式依赖。不要把工作空间 ID、路由 ID 或其他资源 ID 直接当作 `NetworkId`。
- 仅在存在真实顺序要求且隐式引用不足时使用 `DependsOn`，不要为无关资源添加依赖。

## 字段与创建时决策

- `DestinationCidr` 必填，使用 String 参数绑定目的 CIDR。改绑时按调用方指定的来源引用，保留未要求删除的旧参数。按网络设计核对实际值。
- `NetworkId` 是必填 integer，表示路由所属网络资源 ID。JSON 中不要写成字符串；引用参数时参数 `Type` 应为 `Number`，不要按“网络/VPC ID 通常是字符串”的直觉把它改成 `String`。网络来源必须创建前确定，不能留待栈更新改绑。
- `DwResourceGroupId` 是可选 string，表示路由所属资源组 ID。资源组归属必须创建前确定，不要留待栈更新时补写或改绑。它与 Project 的 `ResourceGroupId` 字段名不同，不可互换；也不等同于 `ALIYUN::DataWorks::ResourceGroupRelation` 必填的 `ResourceGroupId`（绑定到空间的资源组唯一标识），路由归属与空间绑定是两回事，见[工作空间与资源组关联](knowledge://clouds/aliyun/products/dataworks/workspace-resource-group-relation.md)。
- 官方资源正文的属性表只列出上述三项；不要把 Project 的 `ProjectIdentifier`、`ResourceGroupId`、`Tags` 等输入误用到 Route，也不要把 `RouteId`、`ResourceId`、`CreateTime` 等返回值当作可写属性。未列出的字段先查当前官方资源定义，不按 API 参数名补写。
- Route 官方属性表未列出对象或列表类可写属性，不要为 Route 虚构 Json 参数或把 Project 的 `Tags` 结构搬过来；通用参数映射规则见[ROS 参数（Parameters）语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)。
- 必填参数省略 `Default`。`Required` 仅影响前端展示。仅保留 `Type` 及明确要求的约束或元数据，见[ROS 参数（Parameters）语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)。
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

根据[官方 Route 返回清单与允许更新标记](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-route)核对实际求值分支。

- **条件为真**：核对创建结果与模板输入，按[DataWorks 官方文档](https://help.aliyun.com/zh/dataworks/)检查路由状态和连通性。只核对返回值时，结论为“已创建，待生效验证”。
- **条件为假**：资源和输出均跳过，缺少输出符合预期。后续切换为创建前，先核对更改集及产品侧现状。
