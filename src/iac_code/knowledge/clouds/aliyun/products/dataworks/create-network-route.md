# 创建 DataWorks 网络路由

返回[大数据开发治理平台 DataWorks 产品入口](knowledge://clouds/aliyun/products/dataworks/dataworks.md)。资源定义见[`ALIYUN::DataWorks::Route`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-route)。

本页用于新建路由、补齐未解析的草稿字段，以及首次创建即失败（必填属性缺失、参数类型不符、引用绑定或输出取值错误）；已创建路由在栈更新时变更失败，转[排查 DataWorks 网络路由变更失败](knowledge://clouds/aliyun/products/dataworks/network-route-update-troubleshooting.md)，不必两页都读。

本页的属性名与返回值名（含大小写）、必填标记、参数类型、更新能力与可用返回值清单均逐字对照上述官方资源定义核实，是写入模板的最终依据，直接采用；不要为同一事实重复查询，也不要重试失败的查询（规则见产品入口的「查询与重试顺序」）。

## 补齐草稿与创建失败的核对顺序

按序核对，命中即在该节处理，无需逐节通读；补齐草稿时按此顺序恢复未解析或误用的字段，其余字段与值原样保留。

1. 资源类型是否为 DataWorks 网络路由、网络资源从哪来 →「何时创建与选择网络来源」。
2. 未解析的参数类型、必填属性与误绑的引用 →「字段与创建时决策」。
3. 输出 ID 语义、资源与输出的条件是否一致 →「输出与条件创建」。
4. 需要确认保留哪些模板顶层部分时 →「最小骨架与字段限定」。

## 何时创建与选择网络来源

- 先确认资源类型：`ALIYUN::DataWorks::Route` 仅用于 DataWorks 网络资源的目的路由，不是通用 VPC 路由表资源；普通 VPC 路由需求改用网络产品对应的 ROS 类型。
- 需要为 DataWorks 网络资源创建目的路由时，声明 `ALIYUN::DataWorks::Route`，并显式写 `Properties`；必填属性为 `DestinationCidr` 与 `NetworkId`。
- 复用已有网络资源时，由调用方提供网络资源 ID，用 `Type: Number` 参数或整数值传入 `NetworkId`，不要为了引用已有网络而新建网络资源。
- 网络资源需要同栈创建时，先查询该网络资源类型的官方 schema，确认可用输出和引用方式；只有确认输出是网络资源 ID 后，才用 `Ref` 或 `Fn::GetAtt` 建立隐式依赖。不要把工作空间 ID、路由 ID 或其他资源 ID 直接当作 `NetworkId`。
- 仅在存在真实顺序要求且隐式引用不足时使用 `DependsOn`，不要为无关资源添加依赖。

## 字段与创建时决策

- `DestinationCidr` 是必填 string，表示基于目的地的路由 CIDR 地址块；用参数承载时该参数 `Type` 为 `String`，引用目标应是承载 CIDR 取值的参数，不要误引同模板中语义不同的其他业务参数。官方资源定义未给出额外校验规则；具体 CIDR 取值以网络设计为准，不把摘录当作完整白名单。
- `NetworkId` 是必填 integer，表示路由所属网络资源 ID。JSON 中不要写成字符串；引用参数时参数 `Type` 应为 `Number`，不要按“网络/VPC ID 通常是字符串”的直觉把它改成 `String`。网络来源必须创建前确定，不能留待栈更新改绑。
- 草稿中未解析的参数 `Type` 按其所承载属性的官方类型补齐。对象或列表类属性的通用映射不在本页核实范围，Route 官方属性表也未列出此类可写属性；确需时查[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- `DwResourceGroupId` 是可选 string，表示路由所属资源组 ID。资源组归属必须创建前确定，不要留待栈更新时补写或改绑。它与 Project 的 `ResourceGroupId` 字段名不同，不可互换。
- 资源逻辑 ID、参数名与引用目标以调用方明确给定的为准，逐字沿用；不要用资源类型名（如 Route）替代调用方给定的逻辑 ID，未单独命名的参数按调用方声明的命名约定生成。绑定是否『明确给定』按语义认定：调用方用一个名称指代本资源（即使措辞只是『该名称对应本资源』），且输出标识沿用同一名称时，该名称就是资源的逻辑 ID 绑定，不视为未指定逻辑 ID，也不因此改用资源类型名；此时输出 `Fn::GetAtt` 必须指向该名称的资源，参数命名也按该名称与调用方声明的命名约定生成。参数 `Ref` 与输出引用必须指向同一逻辑 ID 的资源；`NetworkId` 的输入绑定指向调用方确认的网络资源 ID，不得改用工作空间或路由标识。
- 官方资源正文的属性表只列出上述三项；不要把 Project 的 `ProjectIdentifier`、`ResourceGroupId`、`Tags` 等输入误用到 Route，也不要把 `RouteId`、`ResourceId`、`CreateTime` 等返回值当作可写属性；未列出的字段先查当前官方资源定义，不按 API 参数名补写。
- 允许更新标记的逐项对照与变更失败分流见[排查 DataWorks 网络路由变更失败](knowledge://clouds/aliyun/products/dataworks/network-route-update-troubleshooting.md)的第二步、第三步。

## 最小骨架与字段限定

- 按官方[ROS 模板结构](https://help.aliyun.com/zh/ros/user-guide/template-structure)，`ROSTemplateFormatVersion` 是必选的模板格式版本声明，当前取值 `2015-09-01`；它属于模板骨架，不是 `Metadata`。调用方要求「不另加条件、依赖、元数据或策略」时，排除的是 `Conditions`、`DependsOn`、`Metadata`、策略等附加内容，不包括该版本声明，不必为确认这一点打开共享 ROS 规范。
- 调用方限定只使用被要求字段时，模板只保留 `ROSTemplateFormatVersion` 与任务需要的 `Parameters`、`Resources`、`Outputs`；`Description`、`Mappings`、`Rules` 等可选部分不添加；必填属性、参数类型、绑定与输出表达式按本页已核实结论直接写入。

## 输出与条件创建

可用 `Fn::GetAtt` 输出包括 `RouteId`、`ResourceId`、`CreateTime`、`DestinationCidr`、`NetworkId`、`DwResourceGroupId`。

- `RouteId` 是路由 ID；`ResourceId` 是路由所属网络资源的标识符。二者语义不同，不得互换。
- `NetworkId` 输出是路由所属网络资源 ID。输出前先确认下游需要的 ID 语义；不要用路由输出去引用网络资源本身，除非目标资源 schema 明确接受该输出。
- 下游需要路由 ID 时，用 `Fn::GetAtt` 读取资源创建后返回的 `RouteId`，不要以引用资源自身或回显输入参数代替资源返回值。已核实的官方摘录未给出 `Ref` 对 Route 的返回语义；依赖 `Ref` 前先查询当前 schema。
- 调用方明确指定输出表达式或引用目标时逐字写入，即使本页或共享规范示例使用其他有效写法。
- 调用方限定只使用被要求字段时，参数与输出不额外添加 `Description`、`Label` 等描述类字段；共享规范中「输出必须定义 Label」等通用装饰建议让位于该约束。可写属性与返回值以官方 schema 为界，不虚构 schema 外字段。
- 按条件创建或跳过路由时，资源与读取其属性的输出使用同一条件，避免资源被跳过后输出仍尝试取属性。草稿中二者条件不一致时，按业务启用取值选用模板中已存在的条件，把资源与输出改为同一条件，不新建条件；通用条件写法见[ROS 原生模板规范](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 易错边界

- 若网络资源类型不在本目录覆盖范围，必须查询其 schema 后再写引用；不能凭字段名或 API 参数推断 ROS 层级。
