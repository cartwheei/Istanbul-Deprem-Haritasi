import "./EarthQuakeInfo.css";

const EarthQuakeInfo = ({ earthQuake }) => {
  const earthquakeDate = new Date(earthQuake.time).toLocaleDateString("tr-TR");
  return (
    <div className="earthQuakeInfo">
      <table>
        <tbody>
          <tr>
            <th>Adres:</th>
            <td>{earthQuake.title}</td>
          </tr>
          <tr>
            <th>Tarih:</th>
            <td>{earthquakeDate}</td>
          </tr>
          <tr>
            <th>Büyüklük:</th>
            <td>{earthQuake.mag}</td>
          </tr>
          <tr>
            <th>Enlem:</th>
            <td>{earthQuake.latitude}</td>
          </tr>
          <tr>
            <th>Boylam:</th>
            <td>{earthQuake.longitude}</td>
          </tr>
        </tbody>
      </table>
    </div>
  );
};

export default EarthQuakeInfo;
