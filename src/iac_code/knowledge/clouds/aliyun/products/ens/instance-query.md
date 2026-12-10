# 查询已有 ENS 实例

返回产品入口：[边缘节点服务 ENS](knowledge://clouds/aliyun/products/ens/ens.md)。字段完整定义见 [DATASOURCE::ENS::Instance 官方资源页](https://help.aliyun.com/zh/ros/developer-reference/datasource-ens-instance)。

## 何时采用

只读取单个已存在 ENS 实例的属性，不创建、不修改任何资源：复用模板外已有实例，或同栈回读刚由 `ALIYUN::ENS::Instance` 创建的实例（新建见[创建 ENS 实例](knowledge://clouds/aliyun/products/ens/instance-creation.md)）。输出可供其他资源或 `Outputs` 引用。

需要按条件批量查询多个实例时本类型不适用，改用 `DATASOURCE::ENS::Instances`：可按 `InstanceIds`（最多 100 个）、`EnsRegionIds`、`InstanceName`、`Status`、`PaymentType`、`ImageId`、`InstanceResourceType` 过滤，输出 `Instances` 详情列表与 `InstanceIds`；属性均可选，列表项与 `Instances` 子字段未展开，引用前查官方页（[官方资源页](https://help.aliyun.com/zh/ros/developer-reference/datasource-ens-instances)）。

## 输入怎么给

- `InstanceId`（string，必填，允许更新）：模板外已有实例用已声明参数或字面量；同栈刚创建的实例用 `{"Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"]}`，引用自动建立依赖，数据源在实例创建完成后读取。不要改用 `Ref` 实例资源——其返回值未被官方摘要覆盖，不得假定返回 `InstanceId`。
- `RefreshOptions`（string，可选，允许更新）：官方 AllowedValues 为 `Never`（默认值，从不刷新）、`Always`（始终刷新）。栈更新后希望读到实例最新配置就不能用默认的 `Never`；不要把未刷新的输出当作实时值。

## 可引用输出

`Fn::GetAtt` 可用：DataDisk、EnsRegionId、HostName、ImageId、InstanceId、InstanceName、InstanceType、InternetMaxBandwidthOut、NetworkId、PaymentType、PrivateIpAddress、SecurityId、SystemDisk、VSwitchId。

- 清单中没有 `Status`、`PublicIps`、`PrivateIps`、`Period`、`Quantity`、`UserData`。需要运行状态或公网 IP 时另找查询入口（ENS API 或复数数据源），不要按实例资源输出清单或 API/SDK 返回字段臆造属性。
- `DataDisk`、`SystemDisk` 是复合输出，子字段路径未展开；引用前查官方 schema 确认完整路径，区分 `Properties`、配置对象与列表项，不要凭字段名或 API/SDK 参数推断 ROS 层级。
- `InternetMaxBandwidthOut` 单位 Mbps，只属于本数据源；官方返回值列表写作「最小上行带宽」而示例说明写作最大公网带宽，精确语义以 schema 为准。它与实例输入 `InternetChargeType` 是不同字段。

## 与实例输出的易错边界

`PrivateIps`、`PublicIps`、`UserData`、`Period`、`Quantity` 等仅属于 `ALIYUN::ENS::Instance`；`NetworkId`、`SecurityId`、`InternetMaxBandwidthOut`、`DataDisk`、`SystemDisk` 仅属于本数据源，不得混用。

## 按开关决定是否查询

只在特定环境读取实例信息时，用条件控制数据源是否执行：`Conditions` 中用 `Fn::Equals` 比较，第一个操作数是选择参数的 `{"Ref": "<参数名>"}`，第二个是对应取值字面量（调用方指定 `AllowedValues` 时须与对应项逐字一致）；数据源资源与引用其输出的输出项声明同名 `Condition`（与 `Type`、`Properties` 同级），条件不成立时资源与输出一起跳过，避免输出悬空。调用方要求为每个取值各声明一个条件时逐项写入，即使暂未被引用；不需要开关时省略 `Condition`，不要强加条件。选择参数与 `InstanceId` 的输入参数分别声明，不得把选择参数同时当作数据源输入。条件名、参数名与取值由调用方指定。占位符局部示例（非完整模板）：

```json
{
  "Conditions": {
    "<条件名>": {"Fn::Equals": [{"Ref": "<模式参数>"}, "<环境取值>"]}
  },
  "Resources": {
    "<数据源逻辑ID>": {
      "Type": "DATASOURCE::ENS::Instance",
      "Condition": "<条件名>",
      "Properties": {"InstanceId": {"Ref": "<实例IDString参数>"}}
    }
  },
  "Outputs": {
    "<输出名>": {
      "Condition": "<条件名>",
      "Value": {"Fn::GetAtt": ["<数据源逻辑ID>", "ImageId"]}
    }
  }
}
```

绑定资源的条件化写法相同，见[绑定网络 ACL 到 ENS 网络](knowledge://clouds/aliyun/products/ens/network-acl-binding.md)。

## 容易踩的坑

- 用数据源代替实例资源去「创建」实例，或以为查询会触发实例变更。
- 栈更新后读到旧配置，却忽略了 `RefreshOptions` 默认 `Never`。
- 期望 `Fn::GetAtt` 取回 `Status`、`PublicIps`、`PrivateIps`。
- 直接套用实例资源的输出名给数据源取属性。
