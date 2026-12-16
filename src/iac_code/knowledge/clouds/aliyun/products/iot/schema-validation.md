# 核对资源定义与输出

返回[物联网平台 IoT 入口](knowledge://clouds/aliyun/products/iot/iot.md)。本页只在专题未覆盖字段、需确认可能随产品变化的内容（地域列表、枚举）或需区分创建与只读查询输出时读；字段结论见[注册设备与身份管理](knowledge://clouds/aliyun/products/iot/device-registration.md)与[数据流转规则与设备联动](knowledge://clouds/aliyun/products/iot/rule-forwarding.md)。

## 官方定义优先

- Device 与 Rule 的属性、必填性、条件必填与输出以各自官方资源文档为准（[Device](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-device#reference-2317454)、[Rule](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-rule)）；产品帮助文档已标注停止维护，不按 API/SDK 参数名推断 ROS 属性名与层级。
- `GetResourceType` 返回资源 schema；API 文档元数据描述 API 调用方式，不是资源属性清单。离线摘录被截断时（如 `IotInstanceId` 条件、转发目标枚举）不推断完整约束，查官方完整定义。
- 页内官方链接是出处记录；已核实字段离线可用，只有未覆盖或可能变化的内容才需在线查证。

## 创建与查询输出

- 创建资源与只读查询支持的返回属性不同，分别核对官方 schema；不要用输入参数替代资源返回值，也不要把一个资源的输出套用到另一个资源。
- Device 的合法 `Fn::GetAtt` 输出见设备专题；Rule 的 `ActionId`/`RuleId` 见规则专题。

## 校验边界

- ROS `ValidateTemplate` 等结构校验只证明模板可解析、资源/参数/输出引用在结构上成立，不证明云端权限、库存、部署结果、设备上线或规则实际转发。
- 未实际执行的校验不得宣称已通过；离线核对不代表云端已部署或设备已上线。
