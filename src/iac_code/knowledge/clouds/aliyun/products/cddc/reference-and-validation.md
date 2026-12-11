# 取值引用与模板校验

本页覆盖 CDDC 两类资源的取值引用、离线校验与查证降级判断。

## 选 Ref 还是 Fn::GetAtt

两个函数的合法目标集合不同，分别适用，不能合并成一组规则：

- `Ref` 可以引用已声明资源、已声明参数，以及官方支持列表中的 ROS 伪参数。
- `Fn::GetAtt` 只能取已声明资源（含数据源）的合法输出属性，第一个元素必须是已声明资源的逻辑 ID；不能作用于参数或伪参数，取的也不是 `Properties` 字段。
- `Outputs.<输出名>.Value` 中同样遵守上述规则。

## 输出选择

- `ALIYUN::CDDC::MyBase` 可用输出为 `InstanceIds`（主机实例）、`OrderIds`（订单）；需要可核对的交付标识时优先用这两个，例如 `{"Fn::GetAtt": ["<资源逻辑ID>", "OrderIds"]}`。
- `DATASOURCE::CDDC::DedicatedHostGroup` 的可用输出见[复用与查询已有专属主机组](knowledge://clouds/aliyun/products/cddc/dedicated-host-group-reuse.md)；需要主机组标识时优先用 `DedicatedHostGroupId`。
- 两类资源的 `Ref` 返回值在官方摘要中均未给出（待确认），使用前查官方文档，不要臆测它返回某个标识。

## 类型匹配与参数级字段

引用只是取值，类型仍要匹配：参数类型须与属性类型一致，具体绑定见[规划主机下单与计费](knowledge://clouds/aliyun/products/cddc/mybase-ordering.md)；跨资源传递时逐项核对输出类型，列表型输出不能直传给字符串属性（见复用专题的类型匹配节）。`Type`、`NoEcho` 等是参数级字段，写在 `Parameters` 下对应参数定义内，不要写进资源 `Properties`；敏感或调用方要求隐藏回显的参数可设 `"NoEcho": true`。

## 查证顺序与网络受限时的降级

1. 先看产品入口与随任务提供的离线官方属性摘要。
2. 摘要未覆盖、描述被截断或版本存疑的字段，查目标资源官方文档或 `GetResourceType` schema；仍不能确认的写“待确认”并指明查询目标，不虚构取值、结构或部署能力。
3. 再做模板校验，步骤见下方清单。

在线检索官方文档依赖网络：离线或网络受限环境会报 `Temporary failure in name resolution`，这是环境限制而非查询写法问题，不要对同一检索反复重试，直接降级到本地知识库与离线官方摘要。元数据查询工具（如 `aliyun_api_doc`，入参形如 `{"product": "ros", "action": "GetResourceType"}`）偶发临时不可用：稍候重试一次；仍失败则如实报告临时故障并降级到离线摘要，不得据此断言该 API 不受支持。

## 离线校验清单

1. JSON 解析：离线可用 `python3 -m json.tool`。
2. 结构核对：资源/参数/输出数量、`Ref` 与 `Fn::GetAtt` 的目标是否已声明、必填属性是否齐全、枚举与范围是否越界、条件资源与引用它的输出是否挂同一条件。
3. `ros validate`（ValidateTemplate，或等价离线模板校验）可用时执行，核对资源类型、必填属性、枚举/范围与引用合法性。

工具能力边界：`aliyun_api_doc` 只返回 API/资源元数据，不能执行 ValidateTemplate；云端校验需要 API 执行工具（如 `aliyun_api`），环境未提供时如实说明云端校验不可用，只完成离线 JSON 解析与结构核对。未执行的校验不得宣称已通过，也不得虚构云端校验或部署结果。

校验通过只证明离线层面的结构与属性合法性；库存、权限、配额、部署结果与运行时健康仍未验证。

## 仍需查证的项

生成前按需查官方 `GetResourceType` schema 或对应资源页面（[MyBase](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cddc-mybase)、[DedicatedHostGroup 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-cddc-dedicatedhostgroup)）：`ECSClassList` 列表项内部结构；两类资源的 `Ref` 返回值；数据源输出类型（如 `ZoneIdList`）；`RefreshOptions` 默认值；`PasswordInherit` 与 `OsPassword` 的完整互斥表述；`OsPassword` 其余密码要求；`EcsHostName` 与 `EcsInstanceName` 的完整字符规则；`InternetMaxBandwidthOut` 的上限与大于 0 时的附加条件；创建专属主机组的资源类型与属性。查证不到时标注“待确认”并写明查询目标，不虚构。
