# 设备注册配置与排查（ALIYUN::IOT::Device）

注册新设备前核对地域、产品和实例。仅引用已有设备时确认标识有效，依赖关系见[物联网平台 IoT 产品指南](knowledge://clouds/aliyun/products/iot/iot.md)。

## 地域与部署前置

注册仅支持六个地域：中国（上海）、新加坡、日本（东京）、德国（法兰克福）、美国（硅谷）、美国（弗吉尼亚）。六个地域按列出顺序对应 `cn-shanghai`、`ap-southeast-1`、`ap-northeast-1`、`eu-central-1`、`us-west-1`、`us-east-1`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-device)；名称与 ID 的完整对应见[官方地域和可用区文档](https://help.aliyun.com/zh/document_detail/40654.html)）。该清单只约束设备注册操作，不代表平台其他功能的地域范围；跨地域复制或隔期复用模板时按官方文档最新内容重新核对。

栈的实际部署地域由创建栈时的控制台选择或 `CreateStack` 的 `RegionId` 决定，不在 Device 资源属性里。地域不符时二选一，不要原样部署：改选受支持地域，或栈内不再注册新设备、改为引用既有设备；此时先改命名、实例 ID 或密钥都无效。改选地域前确认目标产品与实例在新地域可用（控制台查看或 `QueryProductList`），不沿用原地域的产品标识；改引用既有设备时确认调用方提供的设备标识可用于目标业务链路。

## 字段约束与配置判断

- `ProductKey` 必填，指向当前账号下已存在的产品（控制台或 `QueryProductList` 核对）；Device 不创建产品。
- `IotInstanceId`：公共实例不指定；非公共实例传实例 ID，设备须与所属产品同实例，同栈设备与规则保持同一实例。
- 创建 LoRaWAN 设备时 `DevEui` 与 `PinCode` 必须同时提供，普通设备不写入这两个条件属性。
- 所有输入均为 String，`DevEui` 也按字符串处理。
- `Fn::GetAtt` 常用 `IotId`（设备唯一标识）、`DeviceName`、`ProductKey`；输出名 `NickName` 与输入属性 `Nickname` 大小写不同；`DeviceSecret` 为敏感设备密钥，除非明确要求不要暴露到 `Outputs`。

## 命名与备注名生效条件

以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-device#reference-2317454)为准，两个名称字段的省略结果不同：

- `DeviceName` 可选，省略时系统随机生成；指定时长度 4–32 个字符，可包含英文字母、数字和特殊字符 `-`、`.`、`_`、`@`、`:`。需要确定名称时显式提供，或通过 `Fn::GetAtt` 读取实际返回的 `DeviceName`。
- `Nickname` 可选，长度 4–64 个字符，允许汉字、大小写字母、数字和下划线，汉字计 2 个字符。系统不会自动生成备注名。

- 需要展示、检索或标注设备用途，或调用方指定 `Nickname` 时，显式传入合规值。否则可省略。

- 输出名为 `NickName`。省略输入时的输出值未明确，查实际创建结果或[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-device#reference-2317454)。

## 注册失败排查顺序

按顺序排查：地域 → 产品标识（`ProductKey`）→ 实例条件（`IotInstanceId`）→ LoRaWAN 条件字段（`DevEui`/`PinCode`）→ 命名（`DeviceName`/`Nickname`）。各项均满足仍失败时，按错误码核对官方资源定义与 API 文档。

## 校验报输入、类型或输出错误时

- **绑定归属**：保留指定参数名与引用目标。仅指定属性名时按调用方规则定名，同步更新 `Ref`。`Fn::GetAtt` 指向资源及其输出属性。控制参数和 Rule 输入不能绑定到 Device 属性。
- **参数类型**：调用方用专用参数直接交付 Device 的单个属性值时，参数声明为 String，属性直接引用该参数；不要把直接交付的字符串值包装成 Json 后再取字段。其余参数的命名与展示字段规则按[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- **输出取值**：`Fn::GetAtt` 只能取该创建资源输出清单内的属性，Device 完整清单为 `DeviceName`、`DeviceSecret`、`IotId`、`IotInstanceId`、`IpAddress`、`NickName`、`NodeType`、`ProductKey`、`ProductName`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-device#reference-2317454)）。只读查询类 API 或数据源资源的返回字段与创建资源的输出不是同一集合，出现类型或输出错误时按各自官方定义核对，不互相套用。
- **必填与展示字段**：调用方说“必填参数 / 无默认值”时，校验含义是不写 `Default`，不是要求写 `Required`。ROS 参数是否真正必填由是否缺少 `Default` 决定；`Required`、`Description`、`Label` 与模板级描述、元数据仅为前端展示或前端效果，不参与校验（[官方 Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。除调用方逐字点名外，不要为了表达必填而添加这些字段。
- **条件创建一致性**：输出条件须与资源条件相同或能蕴含资源已创建，否则该分支对未创建资源取 `Fn::GetAtt` 会失败；复用已有条件先核对实际判断表达式。通用模板结构见[ROS 模板通用实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 相关页面

- 官方设备资源文档（含支持地域与字段约束）：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-device>
