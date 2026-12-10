# 绑定 GWLB 监听器并选择引用方式

本页处理 `ALIYUN::GWLB::Listener` 的装配时机、同栈与复用取舍、条件化输出和字段边界；字段级完整定义见 [`ALIYUN::GWLB::Listener` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-gwlb-listener)。

## 何时装配

- GWLB 实例与后端服务器组确定后再创建监听器。监听器负责把两者关联起来，不创建后端服务器，也不声明 VPC。
- `Properties.LoadBalancerId` 指向 GWLB 实例 ID，`Properties.ServerGroupId` 指向服务器组 ID。二者均必填，且不是 VPC ID，不能互相替代。
- 已核对属性中没有端口、协议或 `VpcId` 字段。GWLB 的“IP 监听、所有端口”是产品能力，不能转写成虚构 ROS 属性；目标版本若有更多字段，以官方 schema 为准。

## 同栈创建与复用

- GWLB 实例本身的 ROS 资源类型未在已核对资料中确认。通常由既有网络架构提供实例，用 String 参数承接 `LoadBalancerId`；确需同栈创建实例，先查官方 ROS 资源目录确认类型与字段，未确认前不虚构。
- `ServerGroupId` 按服务器组生命周期选择：

| 场景 | 写法 | 判断 |
| --- | --- | --- |
| 同栈创建服务器组 | `{"Fn::GetAtt": ["<服务器组逻辑ID>", "ServerGroupId"]}` | ROS 依据引用先创建服务器组，再创建监听器。 |
| 复用已有服务器组 | 声明 String 参数，`{"Ref": "<服务器组ID参数名>"}` | 服务器组生命周期在模板外，用参数承接，避免写死 ID。 |

- `Ref` 直接引用 `ALIYUN::GWLB::ServerGroup` 资源的返回值未在已核对资料中确认；需要服务器组 ID 时优先使用已核实的 `Fn::GetAtt` + `ServerGroupId`。
- 由调用方提供的 GWLB 实例 ID、服务器组 ID 或 VPC ID 都应通过参数进入模板，不在模板中写死具体云资源 ID。

## 条件化与输出

- 条件化创建资源时，引用该资源输出的 `Outputs` 应绑定同一 `Condition`，避免条件不满足时输出仍解析未创建资源。局部写法如下：

```json
{"Condition": "<条件名>", "Value": {"Fn::GetAtt": ["<监听器逻辑ID>", "ListenerId"]}}
```

- 条件函数、条件名、参数取值和操作数顺序属于通用模板表达，按 [ROS 模板专题](knowledge://clouds/aliyun/products/ros/ros-template.md) 处理；产品侧只要求资源、输出和引用方保持一致的条件链。
- 需要输出监听器 ID 时使用 `ListenerId`；`LoadBalancerId`、`ServerGroupId` 等输出可用于把监听关系回传给外部系统。

## 字段与输出边界

- `ListenerDescription` 可选，长度 2~256 字符，支持中英文字母；完整允许字符集在摘录中截断，采用前查官方定义。
- `Tags` 可选，最多 20 项，列表项结构以官方 schema 为准。
- `Fn::GetAtt` 可用输出包括 `ListenerDescription`、`ListenerId`、`LoadBalancerId`、`ServerGroupId`、`Tags`。
- 不要把 ServerGroup 的 `VpcId`、`Scheduler`、`CreateTime` 等属性或输出套用到 Listener，也不要为 Listener 添加 `VpcId`。

## 易错边界

- 缺少 `LoadBalancerId` 或 `ServerGroupId`；把 GWLB 实例 ID、VPC ID 或后端实例 ID 填入 `ServerGroupId`。
- `Fn::GetAtt` 的第一个元素指向参数或伪参数，或第二个元素不在 Listener 官方输出清单内。
- 同栈创建却未建立引用，导致监听器与服务器组的创建顺序失控；复用已有资源却写死 ID，降低模板可移植性。
- 从 ALB/SLB 的监听端口、协议、证书等字段推断 GWLB Listener。
- 条件化资源与输出条件不一致，导致条件不满足时输出引用未创建资源。

## 官方来源

- [`ALIYUN::GWLB::Listener` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-gwlb-listener)
