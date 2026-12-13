# 创建与复用表格存储实例

本页覆盖 `ALIYUN::OTS::Instance` 的创建决策、资源依赖与易错边界；字段约束以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ots-instance)为准。

## 何时新建、何时复用

- **复用已有实例**：模板中不声明实例资源，下游资源（如 `DATASOURCE::OTS::Tables`）直接使用调用方提供的实例名，可 `Ref` 已声明的 String 参数。适合实例由其他栈或人工管理的场景。
- **同栈创建**：声明 `ALIYUN::OTS::Instance`，下游通过其 `Fn::GetAtt` 输出 `InstanceName` 取实例名，形成 ROS 隐式依赖；写法见[查询实例下的表列表](knowledge://clouds/aliyun/products/ots/table-query.md)。
- 创建实例不包含建表；数据表需另行创建，见[数据表操作](https://help.aliyun.com/zh/tablestore/table-store-service/table-operations)。
- 配额影响能否新建：每个阿里云账号最多创建 10 个实例，每个实例内最多创建 64 张表（含数据表、二级索引表和时序表）；需要提高限额可提交工单（[基本概念](https://help.aliyun.com/zh/tablestore/table-store-service/product-overview/basic-concepts)）。

## 命名：创建前定稿

`InstanceName` 必填，不允许更新。`AllowedPattern` 为 `^[a-zA-Z][-a-zA-Z0-9]{1,14}[a-zA-Z0-9]$`：总长 3–16，首字符必须是英文字母，末字符必须是字母或数字，中间允许字母、数字与短划线 `-`。常见非法：数字或短划线开头、短划线结尾、总长小于 3 或大于 16（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ots-instance)）。实例名在同一地域内唯一，出现名称冲突需重新命名（[实例操作](https://help.aliyun.com/zh/tablestore/table-store-service/developer-reference/instance-operations)）。

## 规格选型：创建后不可改

`ClusterType` 可选，服务默认 `SSD`；`AllowedValues` 为 `SSD`、`HYBRID`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ots-instance)）。`ssd` 对应高性能型实例、`hybrid` 对应容量型实例（[实例操作](https://help.aliyun.com/zh/tablestore/table-store-service/developer-reference/instance-operations)）。场景差异（[创建表格存储实例](https://help.aliyun.com/zh/tablestore/table-store-service/create-a-tablestore-instance)）：

- 高性能型：适合在线场景，提供高并发、极低的读写访问延时。
- 容量型：适合离线场景，提供更低成本的数据存储，不适合对访问延时敏感的在线场景。

规格区分计费模式：VCU 模式（原预留模式）仅有一种实例规格，CU 模式（原按量模式）才支持高性能型与容量型之分（[基本概念](https://help.aliyun.com/zh/tablestore/table-store-service/product-overview/basic-concepts)）。

该属性不允许更新（官方资源文档「允许更新：否」），产品侧同样明确创建实例后实例规格无法直接修改（[基本概念](https://help.aliyun.com/zh/tablestore/table-store-service/product-overview/basic-concepts)）。需要更换规格时只能新建目标规格的实例并自行迁移数据，没有原地转换；规格应在创建前按在线/离线场景定稿。

## 网络选型与 VPC 绑定

`Network` 可选，默认 `NORMAL`，`AllowedValues` 为 `NORMAL`、`VPC`、`VPC_CONSOLE`，允许更新（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ots-instance)）。取值语义按 [ALIYUN::OTS::VpcBinder 官方文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ots-vpcbinder)：

- `NORMAL`（默认）：实例对请求来源不做限制。
- `VPC`：实例只允许来自其绑定的专有网络的请求。
- `VPC_CONSOLE`：实例只允许来自控制台和其绑定的专有网络的请求。

操作判断与依赖：

- 新创建实例默认不允许公网访问，只能通过经典网域名、VPC 域名或控制台访问；公网访问需在控制台网络管理中手动开启。收紧为限定 VPC/控制台访问前，确认业务无公网或经典网访问，避免业务中断（[管理实例网络访问类型](https://help.aliyun.com/zh/tablestore/table-store-service/network-security-management)）。
- 绑定 VPC 不是 `ALIYUN::OTS::Instance` 的属性，使用 `ALIYUN::OTS::VpcBinder`：必填 `InstanceName` 与 `Vpcs` 列表；`Vpcs` 每项含 `VpcId`（与实例同账号、同地域）、`InstanceVpcName`（实例下唯一）、`VirtualSwitchId`（属于该 VPC）、`Network`。绑定后的 VPC 内访问域名与私网地址由该资源的 `Domains`、`Endpoints` 输出提供（[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ots-vpcbinder)）。

## 描述与标签

- `Description` 可选，最多 256 字符。
- `Tags` 可选，是列表而非键值映射，创建时最多 5 项；每项含 `Key`（必填，1–128 字符）与 `Value`（可选，0–128 字符），完整路径为 `Properties.Tags[].Key` / `Properties.Tags[].Value`，取值前缀限制见官方 Tags 属性定义。最短局部片段（常见示例取值）：

```json
"Tags": [{"Key": "Environment", "Value": "test"}]
```

（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ots-instance)）

## 输出与连接信息

`Fn::GetAtt` 可用输出属性：`InstanceName`、`PrivateEndpoint`（私网地址）、`PublicEndpoint`（公网地址）、`VpcEndpoint`（专有网络终端节点）。各端点的实际可用性随网络配置与实例状态变化，以实际返回为准，不要假设全部可用；VPC 内连接信息优先取 `ALIYUN::OTS::VpcBinder` 的 `Domains`/`Endpoints`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ots-instance)）。

## 易错边界

- 不得凭 API/SDK 参数名推断 ROS 属性名或层级；其他部署模式的条件必选项、本页未覆盖的字段，查官方 ROS 资源目录或 `GetResourceType`，不虚构属性。
- 新版实例由 [ALIYUN::OTS::InstanceV2](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ots-instancev2) 管理，属性与本资源不通用（如描述字段为 `InstanceDescription`，网络控制用 `NetworkSourceACL`/`NetworkTypeACL`），涉及时另行核对官方定义。
