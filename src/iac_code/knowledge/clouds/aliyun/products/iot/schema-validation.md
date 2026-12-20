# 核对资源定义与输出

返回[物联网平台 IoT 入口](knowledge://clouds/aliyun/products/iot/iot.md)。本页只在专题未覆盖字段、需确认可能随产品变化的内容（地域列表、枚举）或需区分创建与只读查询输出时读；字段结论见[注册设备与身份管理](knowledge://clouds/aliyun/products/iot/device-registration.md)、[创建设备分组与命名验收](knowledge://clouds/aliyun/products/iot/device-group.md)与[数据流转规则与设备联动](knowledge://clouds/aliyun/products/iot/rule-forwarding.md)。

## 官方定义优先

- Device、DeviceGroup 与 Rule 的属性、必填性、条件必填与输出以各自官方资源文档为准（[Device](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-device#reference-2317454)、[DeviceGroup](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-devicegroup)、[Rule](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-rule)）；产品帮助文档已标注停止维护，不按 API/SDK 参数名推断 ROS 属性名与层级。
- `GetResourceType` 返回资源 schema；API 文档元数据描述 API 调用方式，不是资源属性清单。离线摘录被截断时（如 `IotInstanceId` 条件、转发目标枚举）不推断完整约束，查官方完整定义。
- 页内官方链接是出处记录；已核实字段离线可用。先读入口与对应专题的已核实结论，只有未覆盖、被截断或可能随产品变化的内容（地域列表、枚举、条件必填）才在线查官方资源文档或 `GetResourceType`；仍缺时给出查询入口，不推断缺失约束。
- 在线查证遇瞬时故障（名称解析失败、元数据暂时不可用等）不等于资源或 API 不受支持：回退到已核实的离线结论与页内官方链接并如实说明临时失败，不据此改写已核实字段约束，也不据此跳过或削弱模板校验。

## 创建与查询输出

- 创建资源与只读查询支持的返回属性不同，分别核对官方 schema；不要用输入参数替代资源返回值，也不要把一个资源的输出套用到另一个资源。
- Device 的合法 `Fn::GetAtt` 输出见设备专题；DeviceGroup 的 `GroupId`/`IotInstanceId` 见[分组专题](knowledge://clouds/aliyun/products/iot/device-group.md)；Rule 的 `ActionId`/`RuleId` 见规则专题。

## 属性名与输入参数

- 资源属性名与承载其取值的参数名是两层：属性名按官方 schema 拼写，参数名由调用方明确绑定和[参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)决定，不要因为属性叫 `GroupName`、`IotInstanceId` 就把已绑定的参数改名。参数改名后逐项回读资源属性引用与下游输出引用，确认没有指向已不存在的参数。
- 参数类型跟随所服务属性的 schema 类型，按目标资源官方属性表核对（如 Rule 的 `TopicType` 为 integer、`RuleAction` 为列表），不按参数名或用途推断。
- 必填分两层：资源属性必填看官方属性表的「必须」列（`GroupName` 必填、`IotInstanceId` 可选）；参数是否必须传值取决于有没有 `Default`——未定义默认值又未传值，创建资源栈即报错。
- **「必填参数」的落地写法是不定义 `Default`，不是补一个必填标记**：`Required` 只设定控制台表单是否显示必填，官方原文为「该参数仅在前端体现效果，并不影响参数的验证」。写 `Required` 不会让带默认值的参数变成必须传值，省略它也不会让无默认值的参数变成可选。调用方要求参数必填、无默认值时，不写 `Default` 即已满足，不需要为此另加 `Required`；只有明确需要控制台表单展示效果时才使用该键（[ROS 模板参数语法与属性说明](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- 同名属性不跨资源通用：`IotInstanceId` 在 Device、DeviceGroup、Rule 上各自指向该资源所在实例，共用同一输入前先确认是同一实例；接入前按目标资源自己的属性表核对，不要把某资源专有的输入接到没有该属性的资源上。

## 校验边界

- ROS `ValidateTemplate` 等结构校验只证明模板可解析、资源/参数/输出引用在结构上成立，不证明云端权限、库存、部署结果、设备上线或规则实际转发。
- 未实际执行的校验不得宣称已通过；离线核对不代表云端已部署或设备已上线。
