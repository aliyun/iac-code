# 排查 DataWorks 网络路由变更失败

返回[大数据开发治理平台 DataWorks 产品入口](knowledge://clouds/aliyun/products/dataworks/dataworks.md)。资源定义见[`ALIYUN::DataWorks::Route`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-route)。

本页用于 ROS 栈已创建或维护 DataWorks 网络路由，栈更新出现路由变更失败，或计划在创建后补写、改绑网络与资源组归属。第一步是必做前置确认，其后按本次实际改动落到对应分支；命中即在该分支处理，不必逐节通读。每步已给出作判断所需的已核实结论，直接采用，不要为同一事实再打开创建专题或重复查询（规则见产品入口的「查询与重试顺序」）；创建专题链接均为可选补充，仅在需要完整字段语义、输出清单或通用写法时打开。首次创建即失败（必填属性缺失、参数类型不符、输出取值错误）不属于本页范围，直接看[创建 DataWorks 网络路由](knowledge://clouds/aliyun/products/dataworks/create-network-route.md)的「字段与创建时决策」或「输出与条件创建」。

## 按现象直达分支

以下直达均以完成第一步前置确认为前提；改动字段不明时先经第二步定位再分流。

- 不确定该不该用本资源，或需求其实是普通 VPC 路由表/路由条目：第一步。
- 更新失败且改动了网络或资源组归属（含创建时未填、事后补写）：第三步，按不可更新分流。
- 只改了目的 CIDR 仍失败，或怀疑业务属性绑定了错误参数：第四步。
- 下游引用到错误的网络或路由对象、网络资源不可用，或出现类型/输出属性错误：第五步。
- 资源被条件跳过而输出仍取属性：第六步。
- 改动范围不明，或改动不在第二步列出的三个属性内：从第五步继续。

## 第一步：确认资源选择（前置条件）

确认失败对象确实应为 `ALIYUN::DataWorks::Route`：它只用于为 DataWorks 网络资源创建目的路由，不是通用 VPC 路由表资源。若需求是普通 VPC 路由表或路由条目，改用对应网络产品的 ROS 类型并查询其官方定义，本页其余步骤不适用。可选补充：[创建 DataWorks 网络路由](knowledge://clouds/aliyun/products/dataworks/create-network-route.md)的「何时创建与选择网络来源」。

## 第二步：定位改动字段，对照允许更新标记

对比变更前后模板，先定位本次栈更新实际改动的 Route 属性，再按下列标记分流；不要一出现更新失败就先归因于模板语法、`Ref`/`Fn::GetAtt` 写法或权限。依据官方 Route 资源正文，影响更新决策的三个可写属性为：

- `DestinationCidr`：string，必填，允许更新。基于目的地的路由 CIDR 地址块，转第四步。
- `NetworkId`：integer，必填，不允许更新。路由所属网络资源 ID，转第三步。
- `DwResourceGroupId`：string，可选，不允许更新。路由所属资源组 ID，转第三步；创建时未填写、事后通过栈更新补写同样按不可更新处理。

其他属性与完整约束以当前官方资源定义为准；本页只保留会改变更新决策和排查结论的字段。改动不涉及以上字段或无法确定改动范围时，从第五步继续。可选补充：完整字段语义与参数类型见[创建 DataWorks 网络路由](knowledge://clouds/aliyun/products/dataworks/create-network-route.md)的「字段与创建时决策」。

## 第三步：改动网络或资源组归属——按不可更新分流

- 改动落在 `NetworkId` 或 `DwResourceGroupId` 时，停止把它当可更新字段调试模板语法或权限；网络归属与资源组归属都必须创建前确定，事后通过栈更新补写或改绑不能按普通字段更新处理。
- 业务要求路由归属某个资源组时，在创建前确定 `DwResourceGroupId`，不要留到后续栈更新阶段补写。
- 需要变更归属时，先按资源定义和 DataWorks 产品流程确认可行路径；未核实前不要假设修改字段会安全迁移既有路由，也不要为了绕过限制把路由 ID、工作空间 ID 或资源组 ID 填入 `NetworkId`。
- 官方资源正文只给出“不允许更新”，未给出迁移或改绑流程；本页不推断缺失细节，具体处理方式以当前官方资料为准。

可选补充：创建前如何确定网络来源与归属，见[创建 DataWorks 网络路由](knowledge://clouds/aliyun/products/dataworks/create-network-route.md)的「何时创建与选择网络来源」与「字段与创建时决策」。

## 第四步：改动目的 CIDR——核对绑定、取值与网络设计

- 先核对输入绑定：`DestinationCidr` 应引用真正承载 CIDR 取值的参数或字面量。业务属性若误引用了同模板中语义不同的其他参数，属于绑定错误，改回正确参数即可，不要当作模板语法或权限问题反复调试；调用方明确给定绑定目标时逐字沿用。
- 再核对新旧取值与网络设计是否匹配。官方摘录未给出额外校验规则，不能把摘录当作完整白名单；仍失败时查询当前官方资源定义，再进入第五步。

可选补充：`DestinationCidr` 的参数类型与绑定写法见[创建 DataWorks 网络路由](knowledge://clouds/aliyun/products/dataworks/create-network-route.md)的「字段与创建时决策」。

## 第五步：核对网络资源与三类 ID 语义

- 核对当前 `NetworkId` 与网络资源状态：网络资源应存在且状态可用，传入值必须是网络资源 ID，不是路由 ID、工作空间 ID 或资源组 ID；引用参数时该参数 `Type` 应为 `Number`。
- 涉及输出引用时区分 ID 语义：`RouteId` 是路由 ID；`ResourceId` 是路由所属网络资源的标识符；`NetworkId` 是路由所属网络资源 ID。三者不得互换。
- 出现类型或输出属性错误时，核对所用 `Fn::GetAtt` 属性在 Route 创建资源的返回属性清单内；创建资源与只读查询各自支持的返回属性须分别核对，本目录仅核实了创建资源的返回清单，只读查询的返回属性未核实，使用前查询对应官方定义，不要互相套用。
- 可选补充：完整输出清单与下游选择见[创建 DataWorks 网络路由](knowledge://clouds/aliyun/products/dataworks/create-network-route.md)的「输出与条件创建」。

## 第六步：核对条件创建一致性

若使用条件创建，确认路由资源与读取其属性的输出使用同一条件；资源被跳过后输出仍取属性，是与字段不可更新不同的另一类问题。通用条件写法见[ROS 原生模板规范](knowledge://clouds/aliyun/products/ros/ros-template.md)。可选补充：输出 ID 语义与条件创建结论见[创建 DataWorks 网络路由](knowledge://clouds/aliyun/products/dataworks/create-network-route.md)的「输出与条件创建」。

## 常见误判

- 未先确认资源选择，把普通 VPC 路由需求误用 `ALIYUN::DataWorks::Route`，再在错误的资源上排查更新失败。
- 把 `DwResourceGroupId` 当作类似 `DestinationCidr` 的可更新字段，认为创建后可以补写或改绑。
- 把不可更新字段的更新失败误判为模板语法或权限问题，未先核对官方“允许更新”标记。
- 业务属性误引用其他用途的参数，却在资源类型、语法或权限上反复排查。
- 把 `RouteId`、`ResourceId` 或 `NetworkId` 混用，导致下游引用错误的路由或网络对象。
