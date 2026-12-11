# 网络规划与实例创建

本页说明 `ALIYUN::ASM::ServiceMesh` 的网络依赖、复用与同栈创建的选择、数据面集群与外部注册中心的接入判断，以及按环境条件创建实例的做法，属性依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-asm-servicemesh#concept-2021059)。

## 网络依赖是创建前提

- 实例必须部署在 VPC 内：`VpcId`（string，必填）与 `VSwitches`（list，必填）缺一不可；`VSwitches` 为 vSwitch ID 字符串列表（如 `["vsw-****"]`），且必须属于 `VpcId` 指定的 VPC，跨 VPC 的 vSwitch 是无效配置。
- 列表属性经参数传入时，参数类型须能承载数组结构（如 `Json` 参数整体 `Ref`），不要把列表降级为单个 ID 字符串；`NoEcho` 等参数元数据按调用方要求设置，不默认添加。

## 复用已有网络还是同栈创建

- 复用已有 VPC/vSwitch：由调用方以参数提供网络 ID，网格模板不声明网络资源；适合网络已统一规划的环境，须自行确认所传 vSwitch 属于该 VPC。
- 同栈创建：在同一模板声明 VPC、vSwitch 资源并在网格属性中 `Ref` 引用，引用即建立创建顺序依赖；依赖资源的类型与属性以官方 ROS 资源目录为准。引用目标必须可在模板内解析，同栈方式能在模板内保证 vSwitch 与 VPC 的归属一致。
- 修改既有模板时只调整目标资源与授权部分，不因本网格资源的约束删除既有非目标资源。

## 数据面集群接入

- `GuestCluster`（string，可选）：创建网格实例时可同时添加集群；不指定则不添加。添加数据面集群不是创建网格实例的前置条件，空网格可先建后接。
- `CRAggregationEnabled`（boolean，可选）：允许数据面集群经 Kubernetes API 访问 Istio 资源，要求 ASM 实例版本不低于 v1.9.7.93；低版本实例上开启前先核对版本。

## 外部服务注册中心

- `ConfigSourceEnabled`（boolean，可选）开启外部服务注册中心对接，配合 `ConfigSourceNacosID`（string）指定 Nacos 实例；只在服务确实注册在网格外部时需要，纯 Kubernetes 服务发现场景不必开启。

## 按环境条件创建实例

按环境开关控制是否创建实例时，用一个字符串参数承载环境选择，`AllowedValues` 限定取值；每个环境值在 `Conditions` 中用 `Fn::Equals` 定义条件，第一操作数 `Ref` 选择参数，第二操作数为对应字面值。最短局部结构（名称均为占位符）：

```json
{
  "Conditions": {
    "<条件名>": {"Fn::Equals": [{"Ref": "<选择参数名>"}, "<环境值>"]}
  }
}
```

- 资源级 `"Condition"` 与 `Type`、`Properties` 同级；输出级 `"Condition"` 与 `Value` 同级。条件为假时资源不创建，引用它的输出必须带相同条件。
- 实例输出用 `{"Fn::GetAtt": ["<逻辑ID>", "ServiceMeshId"]}`；`Ref` 的目标是已声明资源、参数或支持的伪参数，`Fn::GetAtt` 只能取已声明资源的合法输出属性，二者目标集合不同。
