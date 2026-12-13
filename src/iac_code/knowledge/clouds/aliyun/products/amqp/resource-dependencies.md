# 复用已有资源与同栈创建

本页说明 Instance、VirtualHost、Queue 的依赖链、两种资源来源场景的引用写法、条件化创建与配置取舍边界。

## 资源关系

- `ALIYUN::AMQP::Instance` 创建实例，`ALIYUN::AMQP::VirtualHost` 在实例中创建 vhost，`ALIYUN::AMQP::Queue` 在指定实例的指定 vhost 下创建队列。
- 创建 vhost 的两个必填字符串属性为 `InstanceId`、`VirtualHost`；当前 schema 将名称最大长度限制为 100（[VirtualHost schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-amqp-virtualhost)）。

## 同栈创建

同模板创建实例、vhost 与队列时，用 `Fn::GetAtt` 建立依赖链，属性引用建立隐式依赖；需要额外声明顺序时使用资源级 `DependsOn` 指向模板中已声明的资源。最短接线片段：

```json
"InstanceId": {"Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"]},
"VirtualHost": {"Fn::GetAtt": ["<vhost逻辑ID>", "VirtualHost"]}
```

vhost 的 `InstanceId` 与队列的 `InstanceId` 均引用实例的 `InstanceId` 输出，队列的 `VirtualHost` 引用 vhost 资源的同名输出 `VirtualHost`，确保先创建 vhost。

## 复用已有资源

- 复用已有实例：通过已声明参数或已知值传入真实实例 ID，不在模板中创建 Instance 资源。
- 复用已有 vhost：队列的 `VirtualHost` 直接填写该实例下真实存在的 vhost 名称；vhost 必须属于同一实例，跨实例引用会失败。
- 不能对未声明的资源使用 `Fn::GetAtt`；复用场景用 `Ref` 引用已声明参数或直接写值。

## 引用边界与返回属性

- `Ref` 的合法目标是已声明资源、已声明参数与支持的 ROS 伪参数（伪参数清单以官方文档为准）；`Fn::GetAtt` 只能写 `["<已声明资源逻辑ID>", "<该资源合法返回属性>"]`，参数与伪参数不能作为被取属性的资源。两者合法目标集不同，不得混用。
- 返回属性全集：Instance 支持 `InstanceId`、`PrivateEndpoint`、`PublicEndpoint`、`ClassicEndpoint`（接入点按实际接入网络选用，见[购买与配置实例](knowledge://clouds/aliyun/products/amqp/instance-provisioning.md)）；VirtualHost 支持 `VirtualHost`；Queue 仅支持 `QueueName`——`InstanceId` 是输入属性而非返回属性，不存在 `QueueId` 等输出。
- 用户明确指定的资源逻辑 ID、参数名、输出名必须逐字保留，引用必须使用这些 ID，不得改名、加后缀或用示例名称替代。

## 条件化创建

按环境或模式选择性创建资源时，在 `Conditions` 中声明条件（如 `{"Fn::Equals": [{"Ref": "<模式参数>"}, "<取值>"]}`），并在资源及其输出上通过 `Condition` 关联同一条件名；条件名必须已在 `Conditions` 中定义。引用条件资源的输出须携带相同条件，否则条件不满足时输出无法解析。

## 配置取舍

- 只补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；可选能力（公网访问、消息轨迹、死信等）仅在用户要求或满足启用条件时写入，并写明启用条件。
- 条件必填属性的触发取值由调用方参数决定、任务又未给出对应取值时，不得虚构取值或新增未要求的参数，保持最小模板并在交付说明中注明该条件约束；用户以文字明确指定的模式、版本或规格仍须显式写入对应 ROS 属性，即使等于服务默认值。
- 修改既有模板时，本页约束仅适用于本次涉及的目标资源，不据此删除或改写既有非目标资源；用户指定的命名及未授权改动的部分一律保留。
