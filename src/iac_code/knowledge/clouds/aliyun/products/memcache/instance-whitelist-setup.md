# 实例与白名单创建配置要点（Memcache）

返回主入口：[云数据库Memcache版](knowledge://clouds/aliyun/products/memcache/memcache.md)。计费与续费联动自检见[实例创建前计费与续费参数自检](knowledge://clouds/aliyun/products/memcache/instance-billing-check.md)。

## 何时使用

栈需要新建 Memcache 实例并配置 IP 访问白名单，或为已有实例单独配置白名单时。本页只收录会改变设计、配置或排查结论的属性与条件；完整属性定义见官方资源文档 [ALIYUN::Memcache::Instance](https://help.aliyun.com/zh/ros/developer-reference/aliyun-memcache-instance#concept-2487539) 与 [ALIYUN::Memcache::Whitelist](https://help.aliyun.com/zh/ros/developer-reference/aliyun-memcache-whitelist#concept-2473472)，或按主入口的字段核对入口查目标环境 `GetResourceType`。

## 实例选型与配置边界

- **必填性结论（创建前排查起点）**：官方资源文档属性表与 `GetResourceType` 属性摘要中，`ALIYUN::Memcache::Instance` 已列出的全部属性均标注可选（必须=否），两份来源均未列出任何无条件必填属性。必填约束只以条件联动出现：`Capacity`/`InstanceClass` 至少其一（见下条）；`ChargeType` 为 `PrePaid` 时 `Period` 必选；`AutoRenew` 为 `true` 时 `AutoRenewPeriod` 必选（明细见[实例创建前计费与续费参数自检](knowledge://clouds/aliyun/products/memcache/instance-billing-check.md)）。调用方要求「按资源定义补齐全部必填属性」时，落实这些条件联动与调用方点名的属性即可，不必为必填性再发起远程查询，也不要把常用属性臆断为无条件必填。对比：`ALIYUN::Memcache::Whitelist` 的 `InstanceId`、`SecurityIps` 才是无条件必填。
- 规格与容量：`Capacity`（integer，单位 MB）与 `InstanceClass`（string，见官方实例规格表）至少提供其一；该约束是否被 ROS 模板校验层强制未验证，生成时按官方说明落实，不要两个都省略。
- 网络：`NetworkType` 默认 `CLASSIC`；使用专有网络取 `VPC`，并以 `VpcId`、`VSwitchId` 指定所属 VPC 与交换机。`VpcId`、`VSwitchId`、`PrivateIpAddress`、`VpcPasswordFree` 在不同 `NetworkType` 下的必填联动未在摘要中完整给出，使用前以官方文档或 Schema 核对。`PrivateIpAddress` 须位于实例所属交换机网段的 CIDR 块内（摘录截断，完整约束以官方为准），指定前先确认网段。
- 可用区：`ZoneId` 为主可用区 ID，可调用 `DescribeZones` 查询可用区。
- 命名与密码：`InstanceName` 长度在文档与 Schema 摘要间存在差异（文档 2~128 字符，摘要 2~80 字符，均要求以字母或汉字开头），以目标环境核对；`Password` 长 8~32 字符，至少包含大写、小写、数字、特殊字符中的三类（完整特殊字符清单以官方文档为准）。
- 免密与白名单是两件事：`VpcPasswordFree`（boolean）开启 VPC 内免密访问，改变口令校验前提；白名单限定来源 IP。只在调用方明确要求时开启免密，并与白名单策略一起考虑。
- 类型易错：`VpcPasswordFree` 是 boolean，不是字符串；`Config` 是 JSON 字符串格式的 string（实例参数配置），不是 map；`BackupPolicy` 才是 map 配置对象，官方标注可更新，其子字段未在摘要中展开，需要时查询官方 Schema 确认 `Properties.BackupPolicy` 下的完整路径，不得凭 API 参数推断。
- 其他可选能力：`ResourceGroupId`（资源组）、`AutoUseCoupon`（是否使用代金券，默认 `false`）、`CouponNo`（优惠码，默认值在文档与摘要间不一致，以官方定义为准）；按调用方要求启用，不主动补齐可选默认值。
- 调用方以文字指定的规格、网络形态或计费方式要落实到对应 ROS 属性，即使等于服务默认值也显式写入；未授权改动的既有属性必须保留。

## 白名单分组规则

- `InstanceId`（string，必填）：目标实例 ID，全局唯一；同模板创建时引用实例资源形成依赖，复用已有实例时 `Ref` 引用调用方提供的 String 参数，要求调用方必填时不设默认值。
- `SecurityIps`（string，必填）：逗号分隔的 IP 字符串，不是数组；最多 1000 个 IP。
- `SecurityIpGroupName`（string，可选）：长度 2~32，`AllowedPattern` 为 `[a-z][a-zA-Z0-9_]*[a-zA-Z0-9]`，即以小写字母开头、以字母或数字结尾，中间可含字母、数字、下划线；大写字母开头不匹配。官方警告：系统生成的白名单分组不可修改；未指定时的默认行为以官方文档为准。
- `SecurityIpGroupAttribute`（string，可选）：默认空；用于区分分组属性，标记为隐藏的分组控制台不展示（摘录截断，细节以官方为准）。
- 白名单资源没有 `InstanceId` 输出属性，取实例 ID 应引用实例资源；可用输出以主入口资源导航表为准。

最短局部示例（尖括号为占位符，非完整模板；逻辑 ID、参数名以调用方指定为准）：

```json
{
  "Resources": {
    "<实例逻辑ID>": {
      "Type": "ALIYUN::Memcache::Instance",
      "Properties": {
        "InstanceClass": "<实例规格>"
      }
    },
    "<白名单逻辑ID>": {
      "Type": "ALIYUN::Memcache::Whitelist",
      "Properties": {
        "InstanceId": {"Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"]},
        "SecurityIps": "<逗号分隔的IP列表>"
      }
    }
  }
}
```

## 引用绑定与输出排查

出现输入参数或输出类错误时，逐个资源核对：

- 绑定语义一致：每个属性引用应指向业务含义一致的参数（如实例规格属性引用规格参数），检查是否误把环境/交付开关类参数当作业务属性输入；开关类参数通常只用于 `Conditions` 判定。调用方明确指定的绑定逐字保留，只核对其余引用与参数的对应关系。
- 输入集合不跨资源混用：实例的规格、网络、口令、计费属性不属于白名单，白名单分组属性（`SecurityIps`、`SecurityIpGroupName` 等）不属于实例，误用另一资源的输入在资源定义层就不成立。
- 参数类型按资源定义：`InstanceClass`、`Password`、`Period` 等是 string，对应参数用 `String`；`Capacity` 是 integer，用 `Number`；`BackupPolicy` 是对象，用 `Json`；`Config` 虽承载 JSON 内容仍是 string，用 `String`。不要按参数名反推类型。
- 必填表达与参数元数据：外部输入（规格、网络标识、口令等）的必填性由**不设 `Default`** 表达——创建资源栈时未传值且无默认值，ROS 即终止创建并报参数错误；给参数设了 `Default` 就是可选输入。`Parameters` 下的 `Required` 字段仅让控制台前端展示必填标记，官方明确「并不影响参数的验证」，不能用它替代无默认值约束，调用方未明确要求时也不要自行添加这类展示元数据。参数定义支持的完整字段以官方 [Parameters参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10) 为准。
- 输出属性按资源核对：`Fn::GetAtt` 只能取该资源支持的输出属性（见主入口资源导航表）；创建类资源与只读查询类资源支持的返回属性集合不同，以各自资源定义为准，不得凭 API 返回字段推断。调用方明确要求读取某个输出属性时，用 `Fn::GetAtt` 取该属性，不要用 `Ref` 资源自身替代。客户端连接信息取实例的 `ConnectionDomain` 与 `Port`，白名单等下游资源取 `InstanceId`。
- 条件联动：资源绑定 `Condition` 时，依赖该资源的输出也应绑定同一条件，避免条件不成立时引用未创建的资源。
