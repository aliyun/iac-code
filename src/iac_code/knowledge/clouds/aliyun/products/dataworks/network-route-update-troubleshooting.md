# 排查 DataWorks 网络路由变更失败

返回[大数据开发治理平台 DataWorks 产品入口](knowledge://clouds/aliyun/products/dataworks/dataworks.md)。资源定义见[`ALIYUN::DataWorks::Route`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-route)。

本页用于 ROS 栈已创建或维护 DataWorks 网络路由，栈更新出现路由变更失败，或计划在创建后补写、改绑网络与资源组归属。若目标路由是外部既有路由、归属不明，或计划把旧路由迁入模板，先见[迁移既有 DataWorks 网络路由](knowledge://clouds/aliyun/products/dataworks/migrate-network-route.md)；本页只处理已属本栈的路由更新。首次创建即失败（必填属性缺失、参数类型不符、输出取值错误）见[创建 DataWorks 网络路由](knowledge://clouds/aliyun/products/dataworks/create-network-route.md)。

## 先确认资源选择

确认失败对象确实应为 `ALIYUN::DataWorks::Route`：它只用于为 DataWorks 网络资源创建目的路由，不是通用 VPC 路由表资源。若需求是普通 VPC 路由表或路由条目，改用对应网络产品的 ROS 类型并查询其官方定义，本页其余判断不适用。同时确认对象确由本栈管理；外部或归属不明路由不按本栈更新失败排查，转迁移专题。

## 按改动字段分流

对比变更前后模板，先定位本次栈更新实际改动的 Route 属性，再按官方允许更新标记分流；不要一出现更新失败就先归因于模板语法、`Ref`/`Fn::GetAtt` 写法或权限。

- `DestinationCidr`：string，必填，允许更新。先核对它是否引用真正承载 CIDR 取值的参数或字面量；业务属性误引用语义不同的其他参数属于绑定错误，应改回正确来源。再核对新旧取值与网络设计是否匹配；官方摘录未给出额外校验规则，不能当作完整白名单。仍失败时查询当前官方资源定义。
- `NetworkId`：integer，必填，不允许更新。路由所属网络资源 ID 必须创建前确定，事后通过栈更新补写或改绑不能按普通字段更新处理。需要变更归属时，先按资源定义和 DataWorks 产品流程确认可行路径；未核实前不要假设修改字段会安全迁移既有路由，也不要为了绕过限制把路由 ID、工作空间 ID 或资源组 ID 填入 `NetworkId`。
- `DwResourceGroupId`：string，可选，不允许更新。路由所属资源组 ID 同样必须创建前确定；创建时未填写、事后通过栈更新补写也按不可更新处理。
- 改动不涉及以上字段或无法确定改动范围时，查询当前官方资源定义；官方资源正文只给出“不允许更新”，未给出迁移或改绑流程，不推断缺失细节。

## 核对网络来源与 ID 语义

- 核对当前 `NetworkId` 与网络资源状态：网络资源应存在且状态可用，传入值必须是网络资源 ID，不是路由 ID、工作空间 ID 或资源组 ID；引用参数时该参数 `Type` 应为 `Number`。
- 涉及输出引用时区分 ID 语义：`RouteId` 是路由 ID；`ResourceId` 是路由所属网络资源的标识符；`NetworkId` 是路由所属网络资源 ID。三者不得互换。
- 出现类型或输出属性错误时，核对所用 `Fn::GetAtt` 属性在 Route 创建资源的返回属性清单内；创建资源与只读查询各自支持的返回属性须分别核对，本目录仅核实了创建资源的返回清单，只读查询的返回属性未核实，使用前查询对应官方定义。

## 条件创建一致性

若使用条件创建，确认路由资源与读取其属性的输出使用同一条件；资源被跳过后输出仍取属性，是与字段不可更新不同的另一类问题。条件跳过分支不产生路由返回，这本身不是创建失败；生效核对与是否重试见[创建 DataWorks 网络路由](knowledge://clouds/aliyun/products/dataworks/create-network-route.md)的“条件创建下的生效核对”。通用条件写法见[ROS 条件（Conditions）语法](https://help.aliyun.com/zh/ros/user-guide/conditions)。

## 常见误判

- 未先确认资源选择，把普通 VPC 路由需求误用 `ALIYUN::DataWorks::Route`，再在错误的资源上排查更新失败。
- 把 `DwResourceGroupId` 当作类似 `DestinationCidr` 的可更新字段，认为创建后可以补写或改绑。
- 把复用已有网络资源误当接管旧路由，未先做迁移前归属判定。
- 把不可更新字段的更新失败误判为模板语法或权限问题，未先核对官方“允许更新”标记。
- 业务属性误引用其他用途的参数，却在资源类型、语法或权限上反复排查。
- 把 `RouteId`、`ResourceId` 或 `NetworkId` 混用，导致下游引用错误的路由或网络对象。
