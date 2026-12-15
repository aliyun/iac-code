# 设备注册地域核对与故障排查（ALIYUN::IOT::Device）

何时用本页：在 ROS 栈内新注册设备，需要地域 ID 对照、命名完整约束、输出清单或分步排查动作时。注册条件与排查顺序的权威表述在主入口[物联网平台 IoT 产品指南](knowledge://clouds/aliyun/products/iot/iot.md)。仅引用既有设备、不在栈内注册时无需地域核对，但仍要确认设备标识来源有效。

## 地域 ID 对照

主入口六地域按列出顺序对应：`cn-shanghai`、`ap-southeast-1`、`ap-northeast-1`、`eu-central-1`、`us-west-1`、`us-east-1`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-device)；名称与 ID 的完整对应见[官方地域和可用区文档](https://help.aliyun.com/zh/document_detail/40654.html)）。该清单只约束设备注册操作，不代表平台其他功能的地域范围；跨地域复制或隔期复用模板时按官方文档最新内容重新核对。

## 部署前：核对栈地域

栈的实际部署地域由创建栈时的控制台选择或 `CreateStack` 的 `RegionId` 决定，不在 Device 资源属性里。改选地域前先确认目标产品与实例在新地域可用（控制台查看或 `QueryProductList`），不沿用原地域的产品标识；改引用既有设备时确认调用方提供的设备标识可用于目标业务链路。

## 注册失败：分步动作

按主入口顺序逐项核对：地域一步用上方 ID 对照栈的实际 `RegionId`，命名一步按下节完整约束核对。各项均满足仍失败时，按错误码核对官方资源定义与 API 文档。

## 命名完整约束

以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-device#reference-2317454)为准：

- `DeviceName` 可选，省略时系统随机生成；指定时长度 4–32 个字符，可包含英文字母、数字和特殊字符 `-`、`.`、`_`、`@`、`:`。
- `Nickname` 可选，长度 4–64 个字符，可包含汉字、大写字母、小写字母、数字和下划线（`_`），一个汉字占 2 个字符。

## 校验报输入、类型或输出错误时

- **绑定归属**（绑定原则以主入口为准）：逐个资源核对调用方明确给出的参数名与引用目标是否逐字保留；以“另传/传入某属性”清单给出的名称是资源属性名而非参数名，对应参数与其余未指定参数按调用方命名规则定名，不沿用裸属性名；下游 `Ref`/`Fn::GetAtt` 同步指向最终参数名，不残留旧名称。排除误绑后再怀疑资源 schema。
- **参数类型**：以主入口的 String 结论为准；其他参数的类型与命名规则按[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- **输出取值**：`Fn::GetAtt` 只能取该创建资源输出清单内的属性，Device 完整清单为 `DeviceName`、`DeviceSecret`、`IotId`、`IotInstanceId`、`IpAddress`、`NickName`、`NodeType`、`ProductKey`、`ProductName`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-device#reference-2317454)）。只读查询类 API 或数据源资源的返回字段与创建资源的输出不是同一集合，出现类型或输出错误时按各自官方定义核对，不互相套用。
- **必填与展示字段**：必填参数靠不设 `Default` 表达；`Required`、`Description`、`Label` 与模板级描述、元数据仅为展示，不参与校验（[官方 Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。只写调用方要求的字段，不自行添加上述展示字段或元数据。
- **条件创建一致性**：输出条件须与资源条件相同或能蕴含资源已创建，否则该分支对未创建资源取 `Fn::GetAtt` 会失败；复用已有条件先核对实际判断表达式。通用模板结构见[ROS 模板通用实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 相关页面

- 主入口：[物联网平台 IoT 产品指南](knowledge://clouds/aliyun/products/iot/iot.md)
- 官方设备资源文档（含支持地域与字段约束）：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-device>
